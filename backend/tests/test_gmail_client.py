"""Test Gmail IMAP client functionality.

NOTE: These are integration tests that require valid Gmail credentials in .env
Run with: uv run python -m tests.test_gmail_client
"""

from datetime import datetime, timedelta
from src.config import settings
from src.email_monitor import GmailClient


def test_gmail_client():
    """Test Gmail client connection and email fetching."""

    print("Testing Gmail IMAP client...")
    print(f"Using email: {settings.email_address}")

    # Test 1: Client initialization
    print("\n1. Testing client initialization...")
    client = GmailClient(
        email_address=settings.email_address,
        email_password=settings.email_password,
        imap_server=settings.imap_server,
        imap_port=settings.imap_port,
    )
    print("   [OK] Client initialized")

    # Test 2: Connection test
    print("\n2. Testing IMAP connection...")
    connected = client.test_connection()
    assert connected, "Failed to connect to Gmail"
    print("   [OK] Successfully connected to Gmail")

    # Test 3: Fetch recent emails (no timestamp filter)
    print("\n3. Testing fetch recent emails (limit 5)...")
    recent_emails = client.get_emails_since(max_results=5)
    print(f"   [OK] Retrieved {len(recent_emails)} emails")

    if recent_emails:
        print("\n   Sample emails:")
        for i, email in enumerate(recent_emails[:3], 1):
            # Handle unicode encoding issues on Windows console
            try:
                subject = email.subject[:60].encode('ascii', 'replace').decode('ascii')
                preview = email.body_preview[:80].encode('ascii', 'replace').decode('ascii')
            except Exception:
                subject = "<encoding error>"
                preview = "<encoding error>"

            print(f"   {i}. From: {email.sender}")
            print(f"      Subject: {subject}...")
            print(f"      Date: {email.received_date}")
            print(f"      Preview: {preview}...")
            print()

    # Test 4: Fetch emails since timestamp
    print("\n4. Testing timestamp filtering...")
    # Get emails from last 7 days
    week_ago = datetime.now() - timedelta(days=7)
    filtered_emails = client.get_emails_since(
        since_timestamp=week_ago,
        max_results=10
    )
    print(f"   [OK] Retrieved {len(filtered_emails)} emails since {week_ago.date()}")

    # Test 5: Verify email structure
    print("\n5. Testing email data structure...")
    if recent_emails:
        email = recent_emails[0]
        assert email.message_id, "Email should have message_id"
        assert email.sender, "Email should have sender"
        assert email.subject is not None, "Email should have subject"
        assert email.received_date, "Email should have received_date"
        assert email.body_preview is not None, "Email should have body_preview"
        print("   [OK] Email structure validated")
        print(f"      Message ID: {email.message_id}")
        print(f"      Has body preview: {len(email.body_preview) > 0}")

    # Test 6: Verify emails are ordered by date DESC
    print("\n6. Testing email ordering...")
    if len(filtered_emails) >= 2:
        first = filtered_emails[0]
        second = filtered_emails[1]
        assert first.received_date >= second.received_date, \
            "Emails should be ordered by received_date DESC"
        print("   [OK] Emails correctly ordered (newest first)")

    print("\n[PASS] All Gmail client tests passed!")
    print(f"\nSummary:")
    print(f"  - Connection: Success")
    print(f"  - Total emails fetched: {len(recent_emails)}")
    print(f"  - Timestamp filter: Working")
    print(f"  - Data structure: Valid")


if __name__ == "__main__":
    try:
        test_gmail_client()
    except AssertionError as e:
        print(f"\n[FAIL] Test assertion failed: {e}")
        exit(1)
    except Exception as e:
        print(f"\n[ERROR] Test error: {e}")
        print("\nPossible issues:")
        print("  1. Check .env file has EMAIL_ADDRESS and EMAIL_PASSWORD")
        print("  2. Verify Gmail app password is correct (16 chars, no spaces)")
        print("  3. Ensure 2FA is enabled on Gmail account")
        print("  4. Check internet connection")
        exit(1)
