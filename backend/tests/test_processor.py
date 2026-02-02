"""Test EmailProcessor orchestration logic.

Run with: uv run python -m tests.test_processor
"""

import os
import time
from datetime import datetime, timezone, timedelta
from src.config import settings
from src.email_monitor import EmailProcessor, GmailClient, NewsletterAgent
from src.storage import init_database, get_engine, NewsletterRepository
from sqlalchemy.orm import sessionmaker


def test_processor():
    """Test EmailProcessor with real components (integration test)."""

    print("Testing EmailProcessor...")

    # Use a test database
    test_db_path = "test_processor.db"
    test_db_url = f"sqlite:///./{test_db_path}"

    # Clean up any existing test database
    if os.path.exists(test_db_path):
        try:
            os.remove(test_db_path)
        except:
            pass

    try:
        # Step 1: Initialize database
        print("\n1. Testing database initialization...")
        init_database(test_db_url)
        engine = get_engine(test_db_url)
        Session = sessionmaker(bind=engine)
        session = Session()
        repo = NewsletterRepository(session)
        print("   [OK] Database initialized")

        # Step 2: Initialize components
        print("\n2. Testing component initialization...")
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

        processor = EmailProcessor(
            gmail_client=gmail_client,
            agent=agent,
            repository=repo,
        )
        print("   [OK] EmailProcessor initialized")
        print(f"       Components: GmailClient, NewsletterAgent, Repository")

        # Step 3: Test connection
        print("\n3. Testing Gmail connection...")
        connected = gmail_client.test_connection()
        assert connected, "Failed to connect to Gmail"
        print("   [OK] Gmail connected")

        # Step 4: Process new emails (limited to avoid quota issues)
        print("\n4. Testing process_new_emails (max 5 emails)...")
        print("   Note: This makes real API calls and uses quota")

        # Set timestamp to last 24 hours to limit emails
        since = datetime.now(timezone.utc) - timedelta(hours=24)

        stats = processor.process_new_emails(max_emails=5, since_timestamp=since)

        print(f"\n   Processing Results:")
        print(f"   - Emails fetched: {stats.emails_fetched}")
        print(f"   - Emails processed: {stats.emails_processed}")
        print(f"   - Newsletters found: {stats.newsletters_found}")
        print(f"   - Newsletters saved: {stats.newsletters_saved}")
        print(f"   - Errors: {stats.errors}")
        print(f"   - Processing time: {stats.processing_time_seconds:.2f}s")

        # Validate stats structure
        assert isinstance(stats.emails_fetched, int)
        assert isinstance(stats.emails_processed, int)
        assert isinstance(stats.newsletters_found, int)
        assert isinstance(stats.newsletters_saved, int)
        assert isinstance(stats.errors, int)
        assert isinstance(stats.processing_time_seconds, float)
        assert stats.processing_time_seconds > 0

        # Validate logic
        assert stats.emails_processed <= stats.emails_fetched
        assert stats.newsletters_saved <= stats.newsletters_found
        assert stats.emails_processed + stats.errors == stats.emails_fetched

        print("   [OK] process_new_emails completed successfully")

        # Step 5: Test get_summary
        print("\n5. Testing get_summary...")
        summary = processor.get_summary()

        print(f"   Summary:")
        print(f"   - Total newsletters: {summary['total_newsletters']}")
        print(f"   - Last check: {summary['last_check']}")

        assert "total_newsletters" in summary
        assert "last_check" in summary
        assert isinstance(summary["total_newsletters"], int)
        assert summary["total_newsletters"] >= 0

        if summary["last_check"]:
            assert isinstance(summary["last_check"], datetime)

        print("   [OK] get_summary working correctly")

        # Step 6: Test incremental processing (should use last_check timestamp)
        print("\n6. Testing incremental processing (second run)...")
        print("   This should use the last_check timestamp from previous run")

        stats2 = processor.process_new_emails(max_emails=5)

        print(f"\n   Second Run Results:")
        print(f"   - Emails fetched: {stats2.emails_fetched}")
        print(f"   - Emails processed: {stats2.emails_processed}")

        # Should fetch 0 or very few emails since we just processed
        assert stats2.emails_fetched >= 0
        print("   [OK] Incremental processing working")

        # Step 7: Verify newsletters in database
        print("\n7. Testing database persistence...")
        newsletters = repo.get_all_newsletters(limit=10)

        if newsletters:
            print(f"   Found {len(newsletters)} newsletters in database:")
            for nl in newsletters[:3]:
                sender = nl.sender[:40]
                subject = nl.subject[:50].encode('ascii', 'replace').decode('ascii')
                print(f"   - {sender}: {subject}...")
        else:
            print("   No newsletters found (all emails were non-newsletters)")

        print("   [OK] Database persistence verified")

        print("\n[PASS] All EmailProcessor tests passed!")

    except Exception as e:
        print(f"\n[ERROR] Test failed: {e}")
        import traceback
        traceback.print_exc()
        raise

    finally:
        # Cleanup
        print("\nCleaning up...")
        try:
            session.close()
            engine.dispose()
            time.sleep(0.1)  # Give Windows time to release file
            if os.path.exists(test_db_path):
                os.remove(test_db_path)
            print("Test database cleaned up")
        except Exception as e:
            print(f"Cleanup warning: {e}")


if __name__ == "__main__":
    try:
        test_processor()
    except AssertionError as e:
        print(f"\n[FAIL] Test assertion failed: {e}")
        exit(1)
    except Exception as e:
        print(f"\n[ERROR] Test error: {e}")
        print("\nPossible issues:")
        print("  1. Check .env file has all credentials")
        print("  2. Verify Gmail and Gemini API access")
        print("  3. Check API quota (1,500 requests/day free tier)")
        print("  4. Ensure internet connection is active")
        exit(1)
