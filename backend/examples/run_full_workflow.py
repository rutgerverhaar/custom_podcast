"""Complete workflow demo: Fetch emails → Classify → Save to database.

This demonstrates all Phase 1-4 components working together:
- GmailClient (Phase 3): Fetch emails via IMAP
- NewsletterAgent (Phase 4): Classify with Gemini AI
- Repository (Phase 2): Save to SQLite database
- Settings (Phase 1): Configuration management

Run with: uv run python -m examples.run_full_workflow
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from datetime import datetime, timedelta, timezone
from src.config import settings
from src.email_monitor import GmailClient, NewsletterAgent
from src.storage import init_database, get_engine, NewsletterRepository
from sqlalchemy.orm import sessionmaker


def safe_print(text: str) -> str:
    """Safely print text with Windows console encoding."""
    try:
        # Try to encode/decode to ASCII to catch problematic characters
        return text.encode('ascii', 'replace').decode('ascii')
    except (UnicodeEncodeError, UnicodeDecodeError, AttributeError):
        return text


def main():
    """Run the complete email monitoring workflow."""

    print("=" * 60)
    print("Newsletter Monitor - Complete Workflow Demo")
    print("=" * 60)

    # Step 1: Initialize database
    print("\n[1/5] Initializing database...")
    init_database(settings.database_url)
    engine = get_engine(settings.database_url)
    Session = sessionmaker(bind=engine)
    session = Session()
    repo = NewsletterRepository(session)
    print(f"      Database ready: {settings.database_url}")

    # Step 2: Initialize Gmail client
    print("\n[2/5] Connecting to Gmail...")
    gmail_client = GmailClient(
        email_address=settings.email_address,
        email_password=settings.email_password,
        imap_server=settings.imap_server,
        imap_port=settings.imap_port,
    )

    if not gmail_client.test_connection():
        print("      ERROR: Failed to connect to Gmail")
        session.close()
        engine.dispose()
        return

    print(f"      Connected to {settings.email_address}")

    # Step 3: Initialize AI agent
    print("\n[3/5] Initializing AI classification agent...")
    agent = NewsletterAgent(
        api_key=settings.gemini_api_key,
        model=settings.agent_model,
        temperature=settings.agent_temperature,
    )
    print(f"      Agent ready: {agent.model_name}")

    # Step 4: Fetch recent emails
    print("\n[4/5] Fetching recent emails...")

    # Get last check timestamp from database
    last_check = repo.get_last_check_timestamp()
    if last_check:
        print(f"      Last check: {last_check}")
        emails = gmail_client.get_emails_since(
            since_timestamp=last_check,
            max_results=10
        )
    else:
        # First run - get emails from last 7 days
        week_ago = datetime.now() - timedelta(days=7)
        print(f"      First run - fetching emails since {week_ago.date()}")
        emails = gmail_client.get_emails_since(
            since_timestamp=week_ago,
            max_results=10
        )

    print(f"      Retrieved {len(emails)} emails")

    if not emails:
        print("\n      No new emails to process")
        session.close()
        engine.dispose()
        return

    # Step 5: Classify and save newsletters
    print("\n[5/5] Classifying and saving newsletters...")
    print("-" * 60)

    newsletter_count = 0
    non_newsletter_count = 0

    for i, email in enumerate(emails, 1):
        print(f"\nEmail {i}/{len(emails)}:")
        print(f"  From: {email.sender}")
        print(f"  Subject: {safe_print(email.subject[:60])}...")

        try:
            # Classify with AI
            result = agent.classify_email(email)

            decision = "NEWSLETTER" if result.is_newsletter else "NOT NEWSLETTER"
            print(f"  Classification: {decision} ({result.confidence})")
            print(f"  Reason: {safe_print(result.reason)}")

            # Save if it's a newsletter
            if result.is_newsletter:
                repo.save_newsletter(
                    message_id=email.message_id,
                    sender=email.sender,
                    subject=email.subject,
                    received_date=email.received_date,
                    body_preview=email.body_preview,
                    classification_confidence=result.confidence,
                    classification_reason=result.reason,
                )
                print(f"  ✓ Saved to database")
                newsletter_count += 1
            else:
                print(f"  ○ Skipped (not a newsletter)")
                non_newsletter_count += 1

        except Exception as e:
            print(f"  ERROR: {e}")
            continue

    # Update last check timestamp
    repo.update_last_check_timestamp(datetime.now(timezone.utc))

    # Summary
    print("\n" + "=" * 60)
    print("Workflow Complete!")
    print("=" * 60)
    print(f"\nResults:")
    print(f"  Emails processed: {len(emails)}")
    print(f"  Newsletters found: {newsletter_count}")
    print(f"  Non-newsletters: {non_newsletter_count}")
    print(f"\nDatabase stats:")
    print(f"  Total newsletters stored: {repo.count_newsletters()}")

    # Show sample of stored newsletters
    print(f"\nRecent newsletters in database:")
    recent = repo.get_all_newsletters(limit=5)
    for nl in recent:
        print(f"  - {nl.sender}: {safe_print(nl.subject[:50])}...")

    # Cleanup
    session.close()
    engine.dispose()

    print(f"\n" + "=" * 60)
    print("Note: This workflow will be automated in Phase 5 (EmailProcessor)")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nWorkflow interrupted by user")
    except Exception as e:
        print(f"\n\nERROR: {e}")
        print("\nPossible issues:")
        print("  1. Check .env has all required credentials")
        print("  2. Verify Gmail app password is correct")
        print("  3. Verify Gemini API key is valid")
        print("  4. Check API quota (1,500 requests/day free tier)")
        import traceback
        traceback.print_exc()
        exit(1)
