"""Example: Using EmailProcessor for newsletter monitoring.

This example demonstrates the clean EmailProcessor API introduced in Phase 5.

Run with: uv run python -m examples.use_processor
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import settings
from src.email_monitor import EmailProcessor, GmailClient, NewsletterAgent
from src.storage import init_database, get_engine, NewsletterRepository
from sqlalchemy.orm import sessionmaker


def main():
    """Example: Process emails using EmailProcessor."""

    print("=" * 60)
    print("EmailProcessor Example - Phase 5")
    print("=" * 60)

    # Setup database
    print("\nInitializing database...")
    init_database(settings.database_url)
    engine = get_engine(settings.database_url)
    Session = sessionmaker(bind=engine)
    session = Session()
    repo = NewsletterRepository(session)

    try:
        # Initialize components
        print("Initializing components...")
        gmail_client = GmailClient(
            email_address=settings.email_address,
            email_password=settings.email_password,
            imap_server=settings.imap_server,
            imap_port=settings.imap_port,
        )

        agent = NewsletterAgent(
            api_key=settings.gemini_api_key,
            model=settings.agent_model,
            temperature=settings.agent_temperature,
        )

        # Create processor
        processor = EmailProcessor(
            gmail_client=gmail_client,
            agent=agent,
            repository=repo,
        )
        print("[OK] EmailProcessor ready")

        # Process new emails (this is the main workflow!)
        print("\nProcessing new emails...")
        print("-" * 60)

        stats = processor.process_new_emails(max_emails=10)

        # Display results
        print("\n" + "=" * 60)
        print("Processing Complete!")
        print("=" * 60)
        print(f"\nResults:")
        print(f"  Emails fetched:      {stats.emails_fetched}")
        print(f"  Emails processed:    {stats.emails_processed}")
        print(f"  Newsletters found:   {stats.newsletters_found}")
        print(f"  Newsletters saved:   {stats.newsletters_saved}")
        print(f"  Errors encountered:  {stats.errors}")
        print(f"  Processing time:     {stats.processing_time_seconds:.2f}s")

        # Get summary
        summary = processor.get_summary()
        print(f"\nDatabase Summary:")
        print(f"  Total newsletters:   {summary['total_newsletters']}")
        print(f"  Last check:          {summary['last_check']}")

        # Show sample newsletters
        if summary['total_newsletters'] > 0:
            print(f"\nRecent newsletters:")
            newsletters = repo.get_all_newsletters(limit=5)
            for nl in newsletters:
                sender = nl.sender[:40]
                subject = nl.subject[:50].encode('ascii', 'replace').decode('ascii')
                print(f"  - {sender}")
                print(f"    {subject}...")

    finally:
        # Cleanup
        print("\nCleaning up...")
        session.close()
        engine.dispose()

    print("\n" + "=" * 60)
    print("Done!")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
    except Exception as e:
        print(f"\n\nERROR: {e}")
        print("\nPossible issues:")
        print("  1. Check .env has all required credentials")
        print("  2. Verify API quota (1,500 requests/day free tier)")
        print("  3. Check internet connection")
        import traceback
        traceback.print_exc()
        exit(1)
