"""Newsletter Monitor CLI - Main entry point.

This is the user-facing command-line interface for the newsletter monitoring system.
It orchestrates the complete workflow: Fetch → Classify → Save newsletters.

Usage:
    uv run python -m src.main                    # Process 1 email (default)
    uv run python -m src.main --max-emails 10    # Process up to 10 emails
    uv run python -m src.main --dry-run          # Test without processing
    uv run python -m src.main --verbose          # Show detailed logs
"""

import sys
import argparse
from datetime import datetime, timezone
from pathlib import Path

from loguru import logger
from sqlalchemy.orm import sessionmaker

from .config import settings
from .email_monitor import EmailProcessor, GmailClient, NewsletterAgent
from .storage import init_database, get_engine, NewsletterRepository
from .personalization.onboarding import run_onboarding, reset_preferences
from .personalization.recommendations import run_recommendations
from .personalization.preference_learner import run_preference_learning


def setup_logging(verbose: bool = False) -> None:
    """Configure logging based on verbosity level.

    Args:
        verbose: If True, show DEBUG logs; otherwise show INFO and above
    """
    # Remove default handler
    logger.remove()

    # Add custom handler with appropriate level
    log_level = "DEBUG" if verbose else settings.log_level
    logger.add(
        sys.stderr,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <level>{message}</level>",
        level=log_level,
        colorize=True,
    )

    logger.info(f"Logging configured at {log_level} level")


def parse_arguments() -> argparse.Namespace:
    """Parse command-line arguments.

    Returns:
        Parsed arguments namespace
    """
    parser = argparse.ArgumentParser(
        description="Newsletter Monitor - AI-powered Gmail newsletter detection",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  uv run python -m src.main                    # Process 1 email (default)
  uv run python -m src.main --max-emails 10    # Process up to 10 emails
  uv run python -m src.main --dry-run          # Test connection without processing
  uv run python -m src.main --verbose          # Show detailed debug logs
  uv run python -m src.main --stats            # Show stats only, no processing
  uv run python -m src.main --onboarding       # Set up personalized preferences
  uv run python -m src.main --reset-preferences # Clear all preferences
  uv run python -m src.main --recommend        # View personalized recommendations
  uv run python -m src.main --recommend --threshold 70  # Custom threshold
  uv run python -m src.main --learn-preferences # Update preferences based on feedback

Note: Requires .env file with EMAIL_ADDRESS, EMAIL_PASSWORD, and GEMINI_API_KEY
        """,
    )

    parser.add_argument(
        "--max-emails",
        type=int,
        default=1,
        metavar="N",
        help="Maximum number of emails to process (default: 1)",
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Test connection and show summary without processing emails",
    )

    parser.add_argument(
        "--stats",
        action="store_true",
        help="Show current statistics without processing new emails",
    )

    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Enable verbose debug logging",
    )

    parser.add_argument(
        "--onboarding",
        action="store_true",
        help="Run interactive preference setup questionnaire",
    )

    parser.add_argument(
        "--reset-preferences",
        action="store_true",
        help="Delete all user preferences and feedback",
    )

    parser.add_argument(
        "--recommend",
        action="store_true",
        help="Show personalized article recommendations and collect ratings",
    )

    parser.add_argument(
        "--threshold",
        type=float,
        default=50.0,
        metavar="N",
        help="Minimum relevance score for recommendations (0-100, default: 50)",
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=10,
        metavar="N",
        help="Maximum recommendations per session (default: 10)",
    )

    parser.add_argument(
        "--learn-preferences",
        action="store_true",
        help="Analyze feedback and suggest preference tier changes",
    )

    parser.add_argument(
        "--auto-apply",
        action="store_true",
        help="Automatically apply preference changes without confirmation",
    )

    return parser.parse_args()


def print_banner(model_name: str) -> None:
    """Print application banner.
    
    Args:
        model_name: Name of the Gemini model being used
    """
    print("=" * 70)
    print("  Newsletter Monitor - AI-Powered Gmail Newsletter Detection")
    print(f"  Powered by {model_name}")
    print("=" * 70)
    print()


def print_summary(processor: EmailProcessor, repo: NewsletterRepository) -> None:
    """Print current database statistics.

    Args:
        processor: EmailProcessor instance
        repo: NewsletterRepository instance
    """
    summary = processor.get_summary()
    print("\n" + "=" * 70)
    print("  Current Statistics")
    print("=" * 70)
    print(f"  Total newsletters stored: {summary['total_newsletters']}")
    if summary["last_check"]:
        print(f"  Last check:               {summary['last_check']}")
    else:
        print("  Last check:               Never")

    # Show recent newsletters
    if summary["total_newsletters"] > 0:
        print("\n  Recent newsletters:")
        newsletters = repo.get_all_newsletters(limit=5)
        for nl in newsletters:
            sender = nl.sender[:40] if len(nl.sender) <= 40 else nl.sender[:37] + "..."
            subject = nl.subject[:50] if len(nl.subject) <= 50 else nl.subject[:47] + "..."
            # Handle non-ASCII characters safely
            try:
                subject_display = subject.encode("ascii", "replace").decode("ascii")
            except (UnicodeEncodeError, UnicodeDecodeError, AttributeError):
                subject_display = subject
            print(f"    - {sender}")
            print(f"      {subject_display}")
    print()


def print_stats(stats) -> None:
    """Print processing statistics.

    Args:
        stats: ProcessingStats object
    """
    print("\n" + "=" * 70)
    print("  Processing Complete!")
    print("=" * 70)
    print(f"  Emails fetched:       {stats.emails_fetched}")
    print(f"  Emails processed:     {stats.emails_processed}")
    print(f"  Newsletters found:    {stats.newsletters_found}")
    print(f"  Newsletters saved:    {stats.newsletters_saved}")
    print(f"  Errors encountered:   {stats.errors}")
    print(f"  Processing time:      {stats.processing_time_seconds:.2f}s")
    print()


def main() -> int:
    """Main CLI entry point.

    Returns:
        Exit code (0 for success, 1 for error)
    """
    args = parse_arguments()

    # Setup logging
    setup_logging(verbose=args.verbose)

    # Print banner
    print_banner(model_name=settings.agent_model)

    # Initialize variables for cleanup in finally block
    session = None
    engine = None

    try:
        # Initialize database
        logger.info("Initializing database...")
        init_database(settings.database_url)
        engine = get_engine(settings.database_url)
        Session = sessionmaker(bind=engine)
        session = Session()
        repo = NewsletterRepository(session)
        logger.info("Database initialized")

        # Handle onboarding and preference reset modes (don't need Gmail/AI)
        if args.onboarding:
            logger.info("Starting onboarding flow...")
            success = run_onboarding(repo)
            return 0 if success else 1

        if args.reset_preferences:
            logger.info("Resetting user preferences...")
            reset_preferences(repo)
            return 0

        if args.recommend:
            logger.info("Starting recommendation session...")
            # Validate threshold and limit
            if not (0.0 <= args.threshold <= 100.0):
                logger.error("Threshold must be between 0 and 100")
                return 1
            if args.limit < 1:
                logger.error("Limit must be at least 1")
                return 1
            success = run_recommendations(
                repo=repo,
                threshold=args.threshold,
                limit=args.limit,
            )
            return 0 if success else 1

        if args.learn_preferences:
            logger.info("Starting preference learning...")
            success = run_preference_learning(
                repo=repo,
                auto_apply=args.auto_apply,
            )
            return 0 if success else 1

        # Initialize components (for normal processing modes)
        logger.info("Initializing Gmail client...")
        gmail_client = GmailClient(
            email_address=settings.email_address,
            email_password=settings.email_password,
            imap_server=settings.imap_server,
            imap_port=settings.imap_port,
        )

        # Test connection
        logger.info("Testing Gmail connection...")
        if not gmail_client.test_connection():
            logger.error("Failed to connect to Gmail. Check credentials in .env file.")
            return 1

        logger.info("Gmail connected successfully")

        logger.info("Initializing AI agent...")
        agent = NewsletterAgent(
            api_key=settings.gemini_api_key,
            model=settings.agent_model,
            temperature=settings.agent_temperature,
        )
        logger.info("AI agent initialized")

        # Create processor
        processor = EmailProcessor(
            gmail_client=gmail_client,
            agent=agent,
            repository=repo,
        )
        logger.info("EmailProcessor ready")

        # Handle different modes
        if args.stats:
            # Stats only mode
            print_summary(processor, repo)
            return 0

        if args.dry_run:
            # Dry run mode - show summary and exit
            print("\n[DRY RUN MODE] Connection successful. No emails processed.\n")
            print_summary(processor, repo)
            return 0

        # Normal processing mode
        email_word = "email" if args.max_emails == 1 else "emails"
        print(f"\nProcessing up to {args.max_emails} new {email_word}...")
        print("This may take a few moments...\n")

        stats = processor.process_new_emails(max_emails=args.max_emails)

        # Print results
        print_stats(stats)
        print_summary(processor, repo)

        logger.info("Newsletter monitoring complete!")
        return 0

    except ValueError as e:
        logger.error(f"Invalid input: {e}")
        return 1
    except KeyboardInterrupt:
        logger.warning("\nInterrupted by user")
        return 1
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        logger.exception("Full traceback:")
        print("\nPossible issues:")
        print("  1. Check .env file has all required credentials")
        print("  2. Verify Gmail app password (not regular password)")
        print("  3. Verify Gemini API key is valid")
        print("  4. Check API quota (1,500 requests/day free tier)")
        print("  5. Ensure internet connection is active")
        return 1
    finally:
        # Always cleanup database resources, regardless of how we exit
        if session is not None:
            logger.debug("Closing database session...")
            session.close()
        if engine is not None:
            logger.debug("Disposing database engine...")
            engine.dispose()


if __name__ == "__main__":
    sys.exit(main())
