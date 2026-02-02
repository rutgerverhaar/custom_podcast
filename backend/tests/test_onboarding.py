"""Unit tests for Phase 8B: User onboarding CLI.

Tests preference collection, validation, and persistence.
"""

from io import StringIO
from unittest.mock import patch
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.storage.models import Base
from src.storage.repository import NewsletterRepository
from src.personalization.onboarding import (
    parse_selection,
    select_topics,
    assign_priorities,
    run_onboarding,
    reset_preferences,
    check_onboarding_status,
)
from src.personalization import PREDEFINED_TOPICS


def setup_test_db():
    """Create in-memory test database."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    return Session(), engine


def test_parse_selection_valid():
    """Test parsing valid comma-separated numbers."""
    # Single number
    assert parse_selection("1", 12) == [1]

    # Multiple numbers
    assert parse_selection("1,2,5", 12) == [1, 2, 5]

    # With spaces
    assert parse_selection(" 1 , 2 , 5 ", 12) == [1, 2, 5]

    # Duplicates removed
    assert parse_selection("1,2,1,3,2", 12) == [1, 2, 3]

    # Empty input
    assert parse_selection("", 12) == []
    assert parse_selection("   ", 12) == []

    print("[PASS] parse_selection with valid input works")


def test_parse_selection_invalid():
    """Test parsing invalid inputs."""
    # Invalid characters
    try:
        parse_selection("1,abc,3", 12)
        assert False, "Should raise ValueError"
    except ValueError as e:
        assert "Invalid input" in str(e)

    # Out of range
    try:
        parse_selection("1,15,3", 12)
        assert False, "Should raise ValueError"
    except ValueError as e:
        assert "Invalid numbers" in str(e)

    # Negative numbers
    try:
        parse_selection("1,-2,3", 12)
        assert False, "Should raise ValueError"
    except ValueError as e:
        assert "Invalid numbers" in str(e)

    print("[PASS] parse_selection rejects invalid input")


def test_select_topics_success():
    """Test interactive topic selection."""
    # Simulate user input: "1,2,5"
    with patch("builtins.input", return_value="1,2,5"):
        selected = select_topics()

        assert len(selected) == 3
        assert selected[0] == PREDEFINED_TOPICS[0]
        assert selected[1] == PREDEFINED_TOPICS[1]
        assert selected[2] == PREDEFINED_TOPICS[4]

    print("[PASS] select_topics works")


def test_select_topics_retry_on_empty():
    """Test that empty selection prompts retry."""
    # First input empty, second valid
    with patch("builtins.input", side_effect=["", "1,2"]):
        with patch("builtins.print"):  # Suppress prints
            selected = select_topics()
            assert len(selected) == 2

    print("[PASS] select_topics retries on empty input")


def test_assign_priorities_all_tiers():
    """Test assigning topics to all priority tiers."""
    topics = ["AI", "Cloud", "Security", "Python"]

    # Simulate: HIGH=1,2, MEDIUM=3, LOW=4
    # Note: After HIGH assigns 1,2, remaining is ["Security", "Python"]
    # So MEDIUM input "1" maps to "Security" (first in remaining)
    # And LOW input "1" maps to "Python" (first in new remaining)
    with patch("builtins.input", side_effect=["1,2", "1", "1"]):
        with patch("builtins.print"):
            interests = assign_priorities(topics)

            assert interests["high"] == ["AI", "Cloud"]
            assert interests["medium"] == ["Security"]
            assert interests["low"] == ["Python"]

    print("[PASS] assign_priorities with all tiers works")


def test_assign_priorities_skip_tiers():
    """Test skipping priority tiers."""
    topics = ["AI", "Cloud"]

    # Skip all tiers
    with patch("builtins.input", side_effect=["", "", ""]):
        with patch("builtins.print"):
            interests = assign_priorities(topics)

            assert interests["high"] == []
            assert interests["medium"] == []
            assert interests["low"] == []

    print("[PASS] assign_priorities with skipped tiers works")


def test_run_onboarding_creates_profile():
    """Test onboarding creates new profile."""
    session, engine = setup_test_db()
    repo = NewsletterRepository(session)

    # Simulate: select topics 1,2, assign HIGH=1, MEDIUM=1 (from remaining), LOW=skip
    with patch("builtins.input", side_effect=["1,2", "1", "1", ""]):
        with patch("builtins.print"):
            success = run_onboarding(repo)

    assert success is True

    # Verify profile created
    profile = repo.get_user_profile()
    assert profile is not None
    assert profile.onboarding_completed is True
    assert PREDEFINED_TOPICS[0] in profile.interests["high"]
    assert PREDEFINED_TOPICS[1] in profile.interests["medium"]

    print("[PASS] run_onboarding creates profile")

    session.close()
    engine.dispose()


def test_run_onboarding_updates_existing():
    """Test onboarding updates existing profile."""
    session, engine = setup_test_db()
    repo = NewsletterRepository(session)

    # Create initial profile
    repo.create_user_profile(
        interests={"high": ["Old Topic"], "medium": [], "low": []}
    )

    # Run onboarding again with new preferences
    with patch("builtins.input", side_effect=["1", "1", "", ""]):
        with patch("builtins.print"):
            success = run_onboarding(repo)

    assert success is True

    # Verify profile updated
    profile = repo.get_user_profile()
    assert profile is not None
    assert "Old Topic" not in str(profile.interests)
    assert PREDEFINED_TOPICS[0] in profile.interests["high"]

    print("[PASS] run_onboarding updates existing profile")

    session.close()
    engine.dispose()


def test_run_onboarding_cancelled():
    """Test onboarding handles cancellation."""
    session, engine = setup_test_db()
    repo = NewsletterRepository(session)

    # Simulate KeyboardInterrupt
    with patch("builtins.input", side_effect=KeyboardInterrupt()):
        with patch("builtins.print"):
            success = run_onboarding(repo)

    assert success is False

    # Verify no profile created
    profile = repo.get_user_profile()
    assert profile is None

    print("[PASS] run_onboarding handles cancellation")

    session.close()
    engine.dispose()


def test_reset_preferences_deletes_profile():
    """Test reset_preferences deletes profile and feedback."""
    session, engine = setup_test_db()
    repo = NewsletterRepository(session)

    # Create profile
    repo.create_user_profile(
        interests={"high": ["AI"], "medium": [], "low": []}
    )

    # Reset
    with patch("builtins.print"):
        deleted = reset_preferences(repo)

    assert deleted is True
    assert repo.get_user_profile() is None

    print("[PASS] reset_preferences deletes profile")

    session.close()
    engine.dispose()


def test_reset_preferences_no_profile():
    """Test reset_preferences handles missing profile."""
    session, engine = setup_test_db()
    repo = NewsletterRepository(session)

    # No profile exists
    with patch("builtins.print"):
        deleted = reset_preferences(repo)

    assert deleted is False

    print("[PASS] reset_preferences handles missing profile")

    session.close()
    engine.dispose()


def test_check_onboarding_status_completed():
    """Test checking onboarding status when completed."""
    session, engine = setup_test_db()
    repo = NewsletterRepository(session)

    # Create profile with onboarding complete
    repo.create_user_profile()
    repo.update_user_interests(
        "default_user",
        {"high": ["AI"], "medium": [], "low": []},
        onboarding_completed=True,
    )

    assert check_onboarding_status(repo) is True

    print("[PASS] check_onboarding_status detects completed")

    session.close()
    engine.dispose()


def test_check_onboarding_status_incomplete():
    """Test checking onboarding status when not completed."""
    session, engine = setup_test_db()
    repo = NewsletterRepository(session)

    # Create profile without completing onboarding
    repo.create_user_profile()

    assert check_onboarding_status(repo) is False

    print("[PASS] check_onboarding_status detects incomplete")

    session.close()
    engine.dispose()


def test_check_onboarding_status_no_profile():
    """Test checking onboarding status with no profile."""
    session, engine = setup_test_db()
    repo = NewsletterRepository(session)

    # No profile
    assert check_onboarding_status(repo) is False

    print("[PASS] check_onboarding_status handles no profile")

    session.close()
    engine.dispose()


def run_all_tests():
    """Run all Phase 8B tests."""
    print("\n" + "=" * 60)
    print("Phase 8B: User Onboarding CLI Tests")
    print("=" * 60 + "\n")

    tests = [
        test_parse_selection_valid,
        test_parse_selection_invalid,
        test_select_topics_success,
        test_select_topics_retry_on_empty,
        test_assign_priorities_all_tiers,
        test_assign_priorities_skip_tiers,
        test_run_onboarding_creates_profile,
        test_run_onboarding_updates_existing,
        test_run_onboarding_cancelled,
        test_reset_preferences_deletes_profile,
        test_reset_preferences_no_profile,
        test_check_onboarding_status_completed,
        test_check_onboarding_status_incomplete,
        test_check_onboarding_status_no_profile,
    ]

    passed = 0
    failed = 0

    for test in tests:
        try:
            test()
            passed += 1
        except Exception as e:
            print(f"[FAIL] {test.__name__}: {e}")
            failed += 1

    print("\n" + "=" * 60)
    print(f"Results: {passed} passed, {failed} failed")
    print("=" * 60)

    if failed == 0:
        print("\n[SUCCESS] All Phase 8B tests passed!")
        return 0
    else:
        print(f"\n[ERROR] {failed} test(s) failed")
        return 1


if __name__ == "__main__":
    import sys
    sys.exit(run_all_tests())
