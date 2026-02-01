"""Test storage layer functionality."""

import os
from datetime import datetime
from sqlalchemy.orm import sessionmaker

from src.storage import init_database, get_engine, NewsletterRepository


def test_storage():
    """Test database initialization, newsletter CRUD, and timestamp tracking."""

    # Use test database
    test_db_path = "test_newsletter.db"
    test_db_url = f"sqlite:///./{test_db_path}"

    # Cleanup old test database
    if os.path.exists(test_db_path):
        os.remove(test_db_path)

    print("Testing storage layer...")

    # Test 1: Database initialization
    print("\n1. Testing database initialization...")
    init_database(test_db_url)
    engine = get_engine(test_db_url)
    Session = sessionmaker(bind=engine)
    session = Session()
    print("   [OK] Database tables created")

    # Test 2: Repository initialization
    print("\n2. Testing repository initialization...")
    repo = NewsletterRepository(session)
    print("   [OK] Repository initialized")

    # Test 3: Save newsletter
    print("\n3. Testing save newsletter...")
    newsletter1 = repo.save_newsletter(
        message_id="test_msg_001",
        sender="newsletter@techcrunch.com",
        subject="This Week in AI - January 2026",
        received_date=datetime(2026, 1, 31, 10, 0, 0),
        body_preview="Here's your weekly AI news roundup...",
        classification_confidence="HIGH",
        classification_reason="Known tech publication with newsletter format",
    )
    assert newsletter1 is not None, "Newsletter should be saved"
    assert newsletter1.id is not None, "Newsletter should have ID"
    assert newsletter1.sender == "newsletter@techcrunch.com"
    print(f"   [OK] Saved newsletter: {newsletter1.subject}")

    # Test 4: Duplicate detection
    print("\n4. Testing duplicate detection...")
    duplicate = repo.save_newsletter(
        message_id="test_msg_001",  # Same message_id
        sender="duplicate@example.com",
        subject="Duplicate",
        received_date=datetime.now(),
    )
    assert duplicate is None, "Duplicate should return None"
    print("   [OK] Duplicate correctly rejected")

    # Test 5: Save multiple newsletters
    print("\n5. Testing multiple newsletters...")
    newsletter2 = repo.save_newsletter(
        message_id="test_msg_002",
        sender="info@thebatch.ai",
        subject="The Batch: Weekly AI News",
        received_date=datetime(2026, 1, 30, 8, 0, 0),
        body_preview="Top AI stories this week...",
        classification_confidence="HIGH",
        classification_reason="Known AI newsletter",
    )
    newsletter3 = repo.save_newsletter(
        message_id="test_msg_003",
        sender="personal@example.com",
        subject="Re: Meeting tomorrow",
        received_date=datetime(2026, 1, 29, 14, 30, 0),
        body_preview="Let's reschedule...",
        classification_confidence="LOW",
        classification_reason="Personal email, not newsletter",
    )
    print(f"   [OK] Saved {2} more newsletters")

    # Test 6: Retrieve all newsletters
    print("\n6. Testing get_all_newsletters...")
    all_newsletters = repo.get_all_newsletters()
    assert len(all_newsletters) == 3, f"Expected 3 newsletters, got {len(all_newsletters)}"
    # Check ordering (most recent first)
    assert all_newsletters[0].message_id == "test_msg_001", "Should be ordered by received_date DESC"
    print(f"   [OK] Retrieved {len(all_newsletters)} newsletters")

    # Test 7: Filter by sender
    print("\n7. Testing get_newsletters_by_sender...")
    techcrunch_newsletters = repo.get_newsletters_by_sender("techcrunch")
    assert len(techcrunch_newsletters) == 1, "Should find 1 TechCrunch newsletter"
    assert techcrunch_newsletters[0].sender == "newsletter@techcrunch.com"
    print(f"   [OK] Found {len(techcrunch_newsletters)} newsletter(s) from TechCrunch")

    # Test 8: Count newsletters
    print("\n8. Testing count_newsletters...")
    count = repo.count_newsletters()
    assert count == 3, f"Expected 3 newsletters, got {count}"
    print(f"   [OK] Total newsletters: {count}")

    # Test 9: Timestamp tracking (no previous check)
    print("\n9. Testing timestamp tracking...")
    last_check = repo.get_last_check_timestamp()
    assert last_check is None, "Should be None on first check"
    print("   [OK] No previous timestamp (as expected)")

    # Test 10: Update timestamp
    print("\n10. Testing update_last_check_timestamp...")
    test_timestamp = datetime(2026, 1, 31, 12, 0, 0)
    repo.update_last_check_timestamp(test_timestamp)
    retrieved_timestamp = repo.get_last_check_timestamp()
    assert retrieved_timestamp is not None, "Timestamp should be saved"
    # Compare without microseconds
    assert retrieved_timestamp.replace(microsecond=0) == test_timestamp.replace(microsecond=0)
    print(f"   [OK] Timestamp saved: {retrieved_timestamp}")

    # Test 11: Update timestamp again (incremental processing simulation)
    print("\n11. Testing timestamp update (incremental)...")
    new_timestamp = datetime(2026, 1, 31, 18, 0, 0)
    repo.update_last_check_timestamp(new_timestamp)
    latest_timestamp = repo.get_last_check_timestamp()
    assert latest_timestamp.replace(microsecond=0) == new_timestamp.replace(microsecond=0)
    print(f"   [OK] Timestamp updated: {latest_timestamp}")

    # Cleanup
    session.close()
    engine.dispose()  # Close all connections before removing file

    # Remove test database
    try:
        os.remove(test_db_path)
    except PermissionError:
        print(f"\n[WARNING] Could not remove {test_db_path} (file in use)")

    print("\n[PASS] All storage tests passed!")


if __name__ == "__main__":
    test_storage()
