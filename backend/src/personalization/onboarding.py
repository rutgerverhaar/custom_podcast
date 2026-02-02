"""User onboarding CLI for preference collection.

Provides interactive questionnaire to collect user topic interests
and assign them to priority tiers (HIGH/MEDIUM/LOW).
"""

from typing import Optional
from loguru import logger

from . import PREDEFINED_TOPICS
from ..storage.repository import NewsletterRepository


def display_welcome() -> None:
    """Display welcome banner for onboarding."""
    print("\n" + "=" * 62)
    print("Welcome to Newsletter Monitor - Let's personalize your feed!")
    print("=" * 62 + "\n")


def display_topics() -> None:
    """Display numbered list of available topics."""
    print("Select topics you're interested in:\n")
    for i, topic in enumerate(PREDEFINED_TOPICS, start=1):
        print(f"{i:2}. {topic}")
    print()


def parse_selection(input_str: str, max_value: int) -> list[int]:
    """Parse comma-separated numbers into list of integers.

    Args:
        input_str: User input string (e.g., "1,2,5")
        max_value: Maximum valid number

    Returns:
        List of valid integers

    Raises:
        ValueError: If input contains invalid numbers
    """
    if not input_str.strip():
        return []

    try:
        numbers = [int(n.strip()) for n in input_str.split(",")]
    except ValueError:
        raise ValueError("Invalid input: please enter numbers only")

    # Validate range
    invalid = [n for n in numbers if n < 1 or n > max_value]
    if invalid:
        raise ValueError(f"Invalid numbers: {invalid}. Must be 1-{max_value}")

    # Remove duplicates while preserving order
    seen = set()
    unique = []
    for n in numbers:
        if n not in seen:
            seen.add(n)
            unique.append(n)

    return unique


def select_topics() -> list[str]:
    """Interactive topic selection.

    Returns:
        List of selected topic strings

    Raises:
        ValueError: If selection is empty or invalid
    """
    display_topics()

    while True:
        try:
            user_input = input("Enter numbers (comma-separated, e.g., 1,2,5): ")
            indices = parse_selection(user_input, len(PREDEFINED_TOPICS))

            if not indices:
                print("❌ Please select at least one topic.\n")
                continue

            selected = [PREDEFINED_TOPICS[i - 1] for i in indices]
            return selected

        except ValueError as e:
            print(f"❌ {e}\n")
        except (KeyboardInterrupt, EOFError):
            print("\n\n❌ Onboarding cancelled.")
            raise


def assign_priorities(selected_topics: list[str]) -> dict[str, list[str]]:
    """Interactive priority assignment to selected topics.

    Args:
        selected_topics: List of topic strings to assign priorities

    Returns:
        Dictionary with keys "high", "medium", "low"
    """
    print("\n" + "=" * 62)
    print("Assign priority to your selected topics")
    print("=" * 62 + "\n")

    remaining = selected_topics.copy()
    interests = {"high": [], "medium": [], "low": []}

    # HIGH priority
    if remaining:
        print("HIGH priority (you definitely want to see these):")
        print(f"Available: {', '.join(remaining)}")

        while True:
            try:
                user_input = input("Enter numbers (or press Enter to skip): ")

                if not user_input.strip():
                    break

                # Map indices to remaining topics
                indices = parse_selection(user_input, len(remaining))
                selected = [remaining[i - 1] for i in indices]

                interests["high"] = selected
                remaining = [t for t in remaining if t not in selected]
                break

            except ValueError as e:
                print(f"❌ {e}\n")

    # MEDIUM priority
    if remaining:
        print(f"\nMEDIUM priority (interesting but not essential):")
        print(f"Available: {', '.join(remaining)}")

        while True:
            try:
                user_input = input("Enter numbers (or press Enter to skip): ")

                if not user_input.strip():
                    break

                indices = parse_selection(user_input, len(remaining))
                selected = [remaining[i - 1] for i in indices]

                interests["medium"] = selected
                remaining = [t for t in remaining if t not in selected]
                break

            except ValueError as e:
                print(f"❌ {e}\n")

    # LOW priority (auto-assign remaining)
    if remaining:
        print(f"\nLOW priority (might be interesting occasionally):")
        print(f"Available: {', '.join(remaining)}")

        while True:
            try:
                user_input = input("Enter numbers (or press Enter to skip): ")

                if not user_input.strip():
                    break

                indices = parse_selection(user_input, len(remaining))
                selected = [remaining[i - 1] for i in indices]

                interests["low"] = selected
                remaining = [t for t in remaining if t not in selected]
                break

            except ValueError as e:
                print(f"❌ {e}\n")

    return interests


def run_onboarding(
    repo: NewsletterRepository,
    user_id: str = "default_user",
) -> bool:
    """Run interactive onboarding flow.

    Args:
        repo: Repository instance
        user_id: User identifier

    Returns:
        True if completed successfully, False if cancelled

    Example:
        >>> from sqlalchemy.orm import Session
        >>> repo = NewsletterRepository(session)
        >>> success = run_onboarding(repo)
    """
    try:
        display_welcome()

        # Step 1: Topic selection
        selected_topics = select_topics()

        # Step 2: Priority assignment
        interests = assign_priorities(selected_topics)

        # Save to database
        existing = repo.get_user_profile(user_id)
        if existing:
            repo.update_user_interests(
                user_id=user_id,
                interests=interests,
                onboarding_completed=True,
            )
            logger.info(f"Updated preferences for {user_id}")
        else:
            repo.create_user_profile(
                user_id=user_id,
                interests=interests,
                onboarding_completed=True,
            )
            logger.info(f"Created profile with preferences for {user_id}")

        # Success message
        print("\n✓ Preferences saved!")
        print("  Run with --recommend to see personalized articles.\n")

        return True

    except (KeyboardInterrupt, EOFError):
        return False
    except Exception as e:
        logger.exception("Onboarding failed")
        print(f"\n❌ Error during onboarding: {e}\n")
        return False


def reset_preferences(
    repo: NewsletterRepository,
    user_id: str = "default_user",
) -> bool:
    """Delete user profile and all associated feedback.

    Args:
        repo: Repository instance
        user_id: User identifier

    Returns:
        True if deleted, False if no profile found

    Example:
        >>> reset_preferences(repo)
        True
    """
    deleted = repo.delete_user_profile(user_id)

    if deleted:
        logger.info(f"Reset preferences for {user_id}")
        print("\n✓ Preferences and feedback deleted.\n")
        return True
    else:
        print("\n⚠ No preferences found to delete.\n")
        return False


def check_onboarding_status(
    repo: NewsletterRepository,
    user_id: str = "default_user",
) -> bool:
    """Check if user has completed onboarding.

    Args:
        repo: Repository instance
        user_id: User identifier

    Returns:
        True if onboarding completed, False otherwise

    Example:
        >>> if not check_onboarding_status(repo):
        ...     print("Please run --onboarding first")
    """
    profile = repo.get_user_profile(user_id)

    if not profile:
        return False

    return profile.onboarding_completed
