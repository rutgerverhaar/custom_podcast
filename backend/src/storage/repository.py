"""Data access layer for newsletter storage."""

from datetime import datetime, timezone
from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from loguru import logger

from .models import Newsletter, MonitorState


class NewsletterRepository:
    """Repository for newsletter data operations.

    Session Lifecycle:
        The caller is responsible for managing the session lifecycle.
        Always close the session when done to prevent connection leaks.

        Example:
            >>> from sqlalchemy.orm import sessionmaker
            >>> Session = sessionmaker(bind=engine)
            >>> session = Session()
            >>> try:
            ...     repo = NewsletterRepository(session)
            ...     repo.save_newsletter(...)
            ...     session.commit()
            ... except Exception:
            ...     session.rollback()
            ...     raise
            ... finally:
            ...     session.close()
    """

    def __init__(self, session: Session):
        """Initialize repository with database session.

        Args:
            session: SQLAlchemy session (caller must manage lifecycle)
        """
        self.session = session

    def save_newsletter(
        self,
        message_id: str,
        sender: str,
        subject: str,
        received_date: datetime,
        body_preview: Optional[str] = None,
        classification_confidence: Optional[str] = None,
        classification_reason: Optional[str] = None,
    ) -> Optional[Newsletter]:
        """Save a newsletter to the database.

        Args:
            message_id: Unique email message ID
            sender: Email sender address
            subject: Email subject
            received_date: Date email was received
            body_preview: Email body preview text
            classification_confidence: Agent confidence level (HIGH/MEDIUM/LOW)
            classification_reason: Agent reasoning

        Returns:
            Newsletter object if saved, None if duplicate

        Example:
            >>> newsletter = repo.save_newsletter(
            ...     message_id="msg123",
            ...     sender="news@techcrunch.com",
            ...     subject="This Week in AI",
            ...     received_date=datetime.now()
            ... )
        """
        newsletter = Newsletter(
            message_id=message_id,
            sender=sender,
            subject=subject,
            received_date=received_date,
            body_preview=body_preview,
            classification_confidence=classification_confidence,
            classification_reason=classification_reason,
        )

        try:
            self.session.add(newsletter)
            self.session.commit()
            logger.info(f"Saved newsletter: {subject[:50]}... from {sender}")
            return newsletter
        except IntegrityError:
            self.session.rollback()
            logger.warning(f"Duplicate newsletter skipped: {message_id}")
            return None

    def get_last_check_timestamp(self) -> Optional[datetime]:
        """Get the timestamp of the last inbox check.

        Returns:
            Last check timestamp or None if never checked

        Example:
            >>> last_check = repo.get_last_check_timestamp()
            >>> if last_check:
            ...     print(f"Last checked: {last_check}")
        """
        state = self.session.query(MonitorState).order_by(MonitorState.id.desc()).first()
        return state.last_check_timestamp if state else None

    def update_last_check_timestamp(self, timestamp: datetime) -> None:
        """Update the last check timestamp.

        Args:
            timestamp: New timestamp to store (timezone-aware timestamps
                      will be converted to naive UTC for consistent storage)

        Example:
            >>> from datetime import datetime
            >>> repo.update_last_check_timestamp(datetime.utcnow())
        """
        # Normalize to naive UTC for consistent storage
        # This prevents "can't compare offset-naive and offset-aware" errors
        if timestamp.tzinfo is not None:
            timestamp = timestamp.astimezone(timezone.utc).replace(tzinfo=None)

        state = MonitorState(last_check_timestamp=timestamp)
        self.session.add(state)
        self.session.commit()
        logger.info(f"Updated last check timestamp to {timestamp}")

    def get_all_newsletters(self, limit: int = 100) -> list[Newsletter]:
        """Retrieve newsletters from database.

        Args:
            limit: Maximum number of newsletters to return

        Returns:
            List of Newsletter objects ordered by received_date DESC

        Example:
            >>> newsletters = repo.get_all_newsletters(limit=10)
            >>> for nl in newsletters:
            ...     print(nl.subject)
        """
        return (
            self.session.query(Newsletter)
            .order_by(Newsletter.received_date.desc())
            .limit(limit)
            .all()
        )

    def get_newsletters_by_sender(self, sender: str) -> list[Newsletter]:
        """Get newsletters from a specific sender.

        Args:
            sender: Email address to filter by (case-insensitive partial match)

        Returns:
            List of Newsletter objects

        Example:
            >>> newsletters = repo.get_newsletters_by_sender("techcrunch.com")
        """
        return (
            self.session.query(Newsletter)
            .filter(Newsletter.sender.ilike(f"%{sender}%"))
            .order_by(Newsletter.received_date.desc())
            .all()
        )

    def count_newsletters(self) -> int:
        """Count total newsletters in database.

        Returns:
            Total number of newsletters

        Example:
            >>> total = repo.count_newsletters()
            >>> print(f"Total newsletters: {total}")
        """
        return self.session.query(Newsletter).count()
