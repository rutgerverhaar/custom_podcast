"""Recommendation CLI for displaying articles and collecting user feedback.

Presents personalized article recommendations to users and collects
star ratings (1-5) or skip feedback to improve future recommendations.
"""

from typing import Optional
from loguru import logger

from ..storage.models import Article, UserProfile
from ..storage.repository import NewsletterRepository

# Sentinel value for quit signal (distinct from valid ratings 1-5 and None for skip)
QUIT_SIGNAL = -1


def display_article(article: Article, index: int, total: int) -> None:
    """Display a single article recommendation.

    Args:
        article: Article object to display
        index: Current article number (1-based)
        total: Total number of articles in session
    """
    print("\n" + "=" * 70)
    print(f"  Article {index} of {total}")
    print("=" * 70)

    # Title
    print(f"\n  {article.title}")

    # Summary (if available)
    if article.summary:
        print(f"\n  {article.summary}")

    # URL (if available)
    if article.url:
        print(f"\n  Link: {article.url}")

    # Topics
    if article.topics:
        topics_str = ", ".join(article.topics)
        print(f"\n  Topics: {topics_str}")

    # Relevance score
    if article.relevance_score is not None:
        print(f"\n  Relevance: {article.relevance_score:.0f}/100")

    print()


def get_rating_input() -> Optional[int]:
    """Prompt user for article rating.

    Returns:
        Rating 1-5, None for skip, or QUIT_SIGNAL (-1) to quit session

    Example:
        >>> rating = get_rating_input()
        >>> if rating == QUIT_SIGNAL:
        ...     print("User quit")
        >>> elif rating is None:
        ...     print("User skipped")
        >>> else:
        ...     print(f"Rating: {rating} stars")
    """
    print("  Rate this article:")
    print("  [1-5] Stars  |  [s] Skip  |  [q] Quit session")
    print()

    while True:
        try:
            user_input = input("  Your rating: ").strip().lower()

            if user_input == "q":
                return QUIT_SIGNAL

            if user_input == "s" or user_input == "":
                return None  # Skip (no rating)

            rating = int(user_input)
            if 1 <= rating <= 5:
                return rating

            print("  Invalid rating. Enter 1-5, 's' to skip, or 'q' to quit.")

        except ValueError:
            print("  Invalid input. Enter 1-5, 's' to skip, or 'q' to quit.")
        except EOFError:
            # Handle non-interactive environments
            return QUIT_SIGNAL


def print_session_summary(
    total_shown: int,
    ratings: list[int],
    skipped: int,
) -> None:
    """Print summary statistics for the recommendation session.

    Args:
        total_shown: Total articles displayed
        ratings: List of ratings given (1-5)
        skipped: Number of articles skipped
    """
    print("\n" + "=" * 70)
    print("  Session Summary")
    print("=" * 70)

    print(f"\n  Articles reviewed: {total_shown}")

    if ratings:
        avg_rating = sum(ratings) / len(ratings)
        rating_counts = {i: ratings.count(i) for i in range(1, 6) if ratings.count(i) > 0}

        print(f"  Articles rated:    {len(ratings)}")
        print(f"  Average rating:    {avg_rating:.1f} stars")

        # Distribution
        print("\n  Rating distribution:")
        for stars in range(5, 0, -1):
            count = rating_counts.get(stars, 0)
            bar = "*" * count
            print(f"    {stars} stars: {bar} ({count})")

    if skipped > 0:
        print(f"\n  Articles skipped:  {skipped}")

    # Quality feedback
    if ratings:
        high_rated = sum(1 for r in ratings if r >= 4)
        if high_rated >= len(ratings) * 0.7:
            print("\n  Great match! Most articles were relevant to you.")
        elif high_rated >= len(ratings) * 0.4:
            print("\n  Good session. Consider updating preferences for better matches.")
        else:
            print("\n  Many low ratings. Run --onboarding to update your preferences.")

    print()


def run_recommendations(
    repo: NewsletterRepository,
    threshold: float = 50.0,
    limit: int = 10,
    user_id: str = "default_user",
) -> bool:
    """Run interactive recommendation session.

    Displays articles above the relevance threshold and collects user feedback
    in the form of star ratings (1-5) or skips.

    Args:
        repo: NewsletterRepository instance
        threshold: Minimum relevance score to show (0-100)
        limit: Maximum articles to show per session
        user_id: User identifier

    Returns:
        True if session completed, False if cancelled or error

    Example:
        >>> success = run_recommendations(repo, threshold=60, limit=5)
    """
    # Check user profile exists and is onboarded
    profile = repo.get_user_profile(user_id)
    if not profile:
        print("\n  No user profile found.")
        print("  Run --onboarding first to set up your preferences.")
        return False

    if not profile.onboarding_completed:
        print("\n  Onboarding not completed.")
        print("  Run --onboarding to finish setting up your preferences.")
        return False

    # Get articles above threshold that haven't been rated
    articles = get_unrated_articles(repo, threshold, limit, user_id)

    if not articles:
        print("\n  No new recommendations available.")
        print(f"  (Looking for articles with relevance >= {threshold:.0f})")
        print("\n  Tips:")
        print("  - Process more emails with --max-emails")
        print("  - Lower threshold with --threshold 30")
        print("  - Check if articles exist with --stats")
        return True

    print(f"\n  Found {len(articles)} article(s) matching your interests.")
    print("  (relevance >= {:.0f})".format(threshold))

    # Session tracking
    ratings = []
    skipped = 0
    shown = 0

    try:
        for i, article in enumerate(articles, 1):
            display_article(article, i, len(articles))

            rating = get_rating_input()

            if rating == QUIT_SIGNAL:
                # User wants to quit
                print("\n  Session ended early.")
                shown = i
                break

            # Save feedback
            repo.save_feedback(article_id=article.id, rating=rating, user_id=user_id)

            if rating is None:
                skipped += 1
                print("  -> Skipped")
            else:
                ratings.append(rating)
                stars = "*" * rating
                print(f"  -> Rated: {stars} ({rating}/5)")

            shown = i

        # Print session summary
        print_session_summary(shown, ratings, skipped)

        logger.info(
            f"Recommendation session complete: {shown} shown, "
            f"{len(ratings)} rated, {skipped} skipped"
        )
        return True

    except KeyboardInterrupt:
        print("\n\n  Session cancelled.")
        if shown > 0:
            print_session_summary(shown, ratings, skipped)
        return False


def get_unrated_articles(
    repo: NewsletterRepository,
    threshold: float,
    limit: int,
    user_id: str,
) -> list[Article]:
    """Get articles above threshold that user hasn't rated yet.

    Args:
        repo: NewsletterRepository instance
        threshold: Minimum relevance score
        limit: Maximum articles to return
        user_id: User identifier

    Returns:
        List of Article objects not yet rated by this user
    """
    # Get all articles above threshold
    candidates = repo.get_articles_above_threshold(threshold, limit=limit * 2)

    if not candidates:
        return []

    # Get article IDs that user has already rated
    existing_feedback = repo.get_feedback_by_user(user_id)
    rated_article_ids = {fb.article_id for fb in existing_feedback}

    # Filter to unrated articles
    unrated = [a for a in candidates if a.id not in rated_article_ids]

    # Return up to limit
    return unrated[:limit]


def check_recommendations_available(
    repo: NewsletterRepository,
    threshold: float = 50.0,
    user_id: str = "default_user",
) -> dict:
    """Check recommendation availability without starting session.

    Args:
        repo: NewsletterRepository instance
        threshold: Minimum relevance score
        user_id: User identifier

    Returns:
        Dict with status info:
        {
            "available": bool,
            "count": int,
            "profile_exists": bool,
            "onboarding_completed": bool,
            "message": str
        }
    """
    result = {
        "available": False,
        "count": 0,
        "profile_exists": False,
        "onboarding_completed": False,
        "message": "",
    }

    profile = repo.get_user_profile(user_id)
    if not profile:
        result["message"] = "No user profile. Run --onboarding first."
        return result

    result["profile_exists"] = True
    result["onboarding_completed"] = profile.onboarding_completed

    if not profile.onboarding_completed:
        result["message"] = "Onboarding not completed. Run --onboarding."
        return result

    articles = get_unrated_articles(repo, threshold, limit=100, user_id=user_id)
    result["count"] = len(articles)

    if articles:
        result["available"] = True
        result["message"] = f"{len(articles)} recommendations available."
    else:
        result["message"] = f"No articles with relevance >= {threshold:.0f}."

    return result
