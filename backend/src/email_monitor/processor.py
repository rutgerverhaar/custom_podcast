"""Email processor orchestration for newsletter monitoring workflow."""

from datetime import datetime, timezone, timedelta
from dataclasses import dataclass
from typing import Optional
from loguru import logger

from .gmail_client import GmailClient, Email
from .agent import NewsletterAgent, ClassificationResult
from ..storage import NewsletterRepository


@dataclass
class ProcessingStats:
    """Statistics from a processing run.

    Attributes:
        emails_fetched: Total emails retrieved from Gmail
        emails_processed: Emails successfully processed (classified)
        newsletters_found: Emails classified as newsletters
        newsletters_saved: Newsletters successfully saved to database
        errors: Number of errors encountered during processing
        processing_time_seconds: Total time taken for processing
    """

    emails_fetched: int
    emails_processed: int
    newsletters_found: int
    newsletters_saved: int
    errors: int
    processing_time_seconds: float


class EmailProcessor:
    """Orchestrates the email monitoring workflow: Fetch → Classify → Save.

    This class coordinates the three main components:
    - GmailClient: Fetches emails from inbox
    - NewsletterAgent: Classifies emails using AI
    - NewsletterRepository: Stores newsletters in database

    Example:
        >>> from src.config import settings
        >>> from src.storage import init_database, get_engine, NewsletterRepository
        >>> from sqlalchemy.orm import sessionmaker
        >>>
        >>> # Setup
        >>> init_database(settings.database_url)
        >>> engine = get_engine(settings.database_url)
        >>> Session = sessionmaker(bind=engine)
        >>> session = Session()
        >>> repo = NewsletterRepository(session)
        >>>
        >>> # Initialize processor
        >>> processor = EmailProcessor(
        ...     gmail_client=GmailClient(settings.email_address, settings.email_password),
        ...     agent=NewsletterAgent(settings.gemini_api_key),
        ...     repository=repo
        ... )
        >>>
        >>> # Process emails
        >>> stats = processor.process_new_emails(max_emails=50)
        >>> print(f"Found {stats.newsletters_found} newsletters")
        >>>
        >>> # Cleanup
        >>> session.close()
        >>> engine.dispose()
    """

    def __init__(
        self,
        gmail_client: GmailClient,
        agent: NewsletterAgent,
        repository: NewsletterRepository,
    ):
        """Initialize email processor with required components.

        Args:
            gmail_client: Gmail IMAP client for fetching emails
            agent: Newsletter classification agent
            repository: Database repository for storing newsletters
        """
        self.gmail_client = gmail_client
        self.agent = agent
        self.repository = repository

        logger.info("EmailProcessor initialized")

    def process_new_emails(
        self,
        max_emails: int = 50,
        since_timestamp: Optional[datetime] = None,
    ) -> ProcessingStats:
        """Process new emails: fetch, classify, and save newsletters.

        This is the main workflow method that:
        1. Fetches emails from Gmail (since last check or specified timestamp)
        2. Classifies each email using the AI agent
        3. Saves newsletters to the database
        4. Updates the last check timestamp

        Args:
            max_emails: Maximum number of emails to fetch
            since_timestamp: Only process emails after this time (None = use last check)

        Returns:
            ProcessingStats with results of the processing run

        Raises:
            ValueError: If max_emails <= 0 or since_timestamp is in the future
            Exception: If critical error occurs (propagates after logging)

        Example:
            >>> stats = processor.process_new_emails(max_emails=100)
            >>> print(f"Processed {stats.emails_processed} emails")
            >>> print(f"Found {stats.newsletters_found} newsletters")
        """
        # Validate inputs
        if max_emails <= 0:
            raise ValueError(f"max_emails must be positive, got {max_emails}")

        if since_timestamp and since_timestamp > datetime.now(timezone.utc):
            raise ValueError("since_timestamp cannot be in the future")

        start_time = datetime.now(timezone.utc)

        try:
            # Step 1: Determine timestamp for incremental processing
            if since_timestamp is None:
                since_timestamp = self.repository.get_last_check_timestamp()
                if since_timestamp:
                    logger.info(f"Using last check timestamp: {since_timestamp}")
                else:
                    # First run - get emails from last 7 days
                    since_timestamp = datetime.now(timezone.utc) - timedelta(days=7)
                    logger.info(f"First run - fetching emails since {since_timestamp}")

            # Step 2: Fetch emails from Gmail
            logger.info(f"Fetching up to {max_emails} emails...")
            emails = self.gmail_client.get_emails_since(
                since_timestamp=since_timestamp,
                max_results=max_emails
            )
            logger.info(f"Fetched {len(emails)} emails")

            if not emails:
                logger.info("No new emails to process")
                # Still update timestamp even if no emails
                self.repository.update_last_check_timestamp(datetime.now(timezone.utc))
                return ProcessingStats(
                    emails_fetched=0,
                    emails_processed=0,
                    newsletters_found=0,
                    newsletters_saved=0,
                    errors=0,
                    processing_time_seconds=(datetime.now(timezone.utc) - start_time).total_seconds(),
                )

            # Step 3: Process each email
            stats = self._process_emails(emails)

            # Step 4: Update last check timestamp
            try:
                self.repository.update_last_check_timestamp(datetime.now(timezone.utc))
                logger.info("Updated last check timestamp")
            except Exception as e:
                logger.error(f"Failed to update timestamp - next run may reprocess emails: {e}")
                # Don't raise - we still want to return stats

            # Calculate total time and return new stats instance (avoid mutation)
            end_time = datetime.now(timezone.utc)
            processing_time = (end_time - start_time).total_seconds()

            logger.info(
                f"Processing complete: {stats.emails_processed}/{stats.emails_fetched} processed, "
                f"{stats.newsletters_found} newsletters found, {stats.errors} errors"
            )

            return ProcessingStats(
                emails_fetched=stats.emails_fetched,
                emails_processed=stats.emails_processed,
                newsletters_found=stats.newsletters_found,
                newsletters_saved=stats.newsletters_saved,
                errors=stats.errors,
                processing_time_seconds=processing_time,
            )

        except Exception as e:
            logger.error(f"Critical error in process_new_emails: {e}")
            raise

    def _process_emails(self, emails: list[Email]) -> ProcessingStats:
        """Process a list of emails: classify and save newsletters.

        Args:
            emails: List of Email objects to process

        Returns:
            ProcessingStats with results (without processing_time_seconds)
        """
        newsletters_found = 0
        newsletters_saved = 0
        emails_processed = 0
        errors = 0

        for email in emails:
            try:
                logger.debug(f"Processing email from {email.sender}: {email.subject}")

                # Classify email
                result = self.agent.classify_email(email)

                if result.is_newsletter:
                    newsletters_found += 1
                    logger.info(
                        f"Newsletter detected from {email.sender} "
                        f"(confidence: {result.confidence})"
                    )

                    # Save to database
                    try:
                        self.repository.save_newsletter(
                            message_id=email.message_id,
                            sender=email.sender,
                            subject=email.subject,
                            received_date=email.received_date,
                            body_preview=email.body_preview,
                            classification_confidence=result.confidence,
                            classification_reason=result.reason,
                        )
                        newsletters_saved += 1
                        logger.debug(f"Saved newsletter: {email.message_id}")
                    except Exception as e:
                        logger.error(f"Failed to save newsletter {email.message_id}: {e}")
                        errors += 1
                else:
                    logger.debug(f"Not a newsletter: {email.sender} ({result.confidence})")

                # Count as processed only after successful classification (not saved)
                # This means: emails_processed + errors = emails_fetched
                emails_processed += 1

            except Exception as e:
                logger.error(f"Failed to process email {email.message_id}: {e}")
                errors += 1
                continue

        return ProcessingStats(
            emails_fetched=len(emails),
            emails_processed=emails_processed,
            newsletters_found=newsletters_found,
            newsletters_saved=newsletters_saved,
            errors=errors,
            processing_time_seconds=0.0,  # Will be set by caller
        )

    def get_summary(self) -> dict:
        """Get summary of stored newsletters.

        Returns:
            Dictionary with summary statistics from the database

        Example:
            >>> summary = processor.get_summary()
            >>> print(f"Total newsletters: {summary['total_newsletters']}")
        """
        return {
            "total_newsletters": self.repository.count_newsletters(),
            "last_check": self.repository.get_last_check_timestamp(),
        }
