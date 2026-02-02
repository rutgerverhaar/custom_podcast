"""Preference learning module for adaptive weight adjustment.

Analyzes user feedback (ratings) to suggest and apply tier changes,
improving recommendation relevance over time.
"""

from collections import defaultdict
from dataclasses import dataclass
from typing import Optional
from loguru import logger

from ..storage.models import Article, UserProfile, ArticleFeedback
from ..storage.repository import NewsletterRepository


# Minimum ratings required before suggesting tier changes
MIN_RATINGS_FOR_CHANGE = 3

# Rating thresholds for tier changes
PROMOTE_THRESHOLD = 4.0  # Avg rating >= 4.0 suggests promotion
DEMOTE_THRESHOLD = 2.0   # Avg rating <= 2.0 suggests demotion


@dataclass
class TopicFeedbackStats:
    """Statistics for a single topic based on user feedback.

    Attributes:
        topic: Topic name
        avg_rating: Average rating (1.0-5.0)
        rating_count: Number of ratings for this topic
        current_tier: Current tier ("high", "medium", "low", or None if not in interests)
    """
    topic: str
    avg_rating: float
    rating_count: int
    current_tier: Optional[str]


@dataclass
class TierChange:
    """Suggested tier change for a topic.

    Attributes:
        topic: Topic name
        from_tier: Current tier (or None if new)
        to_tier: Suggested tier
        reason: Human-readable explanation
        avg_rating: Supporting data
        rating_count: Supporting data
    """
    topic: str
    from_tier: Optional[str]
    to_tier: str
    reason: str
    avg_rating: float
    rating_count: int


class PreferenceLearner:
    """Analyzes feedback to suggest preference tier adjustments.

    Algorithm:
    1. Collect all rated articles with their topics
    2. Calculate average rating per topic
    3. Suggest promotions for topics with avg >= 4.0 (3+ ratings)
    4. Suggest demotions for topics with avg <= 2.0 (3+ ratings)
    5. Optionally apply changes to user profile

    Note:
        This is fully deterministic - no AI/LLM calls involved.
        Tier changes are based purely on numerical feedback analysis.

    Example:
        >>> learner = PreferenceLearner(repo)
        >>> stats = learner.analyze_feedback("default_user")
        >>> changes = learner.suggest_tier_changes(stats, profile)
        >>> learner.apply_changes(changes, profile)
    """

    # Tier hierarchy for promotions/demotions
    TIER_ORDER = ["low", "medium", "high"]

    def __init__(self, repo: NewsletterRepository):
        """Initialize preference learner.

        Args:
            repo: NewsletterRepository for database access
        """
        self.repo = repo
        logger.debug("PreferenceLearner initialized")

    def _normalize_topic(self, topic: str) -> str:
        """Normalize topic for case-insensitive comparison."""
        return topic.lower().strip() if topic else ""

    def _get_tier_for_topic(self, topic: str, profile: UserProfile) -> Optional[str]:
        """Find which tier a topic belongs to (case-insensitive)."""
        normalized = self._normalize_topic(topic)
        for tier in self.TIER_ORDER:
            for t in profile.interests.get(tier, []):
                if self._normalize_topic(t) == normalized:
                    return tier
        return None

    def analyze_feedback(self, user_id: str = "default_user") -> list[TopicFeedbackStats]:
        """Analyze user feedback to compute per-topic statistics.

        Args:
            user_id: User identifier

        Returns:
            List of TopicFeedbackStats, one per topic with ratings
        """
        profile = self.repo.get_user_profile(user_id)
        feedback_list = self.repo.get_feedback_by_user(user_id)

        if not feedback_list:
            logger.info(f"No feedback found for user {user_id}")
            return []

        # Build article cache to avoid N+1 queries
        article_cache: dict[int, Article] = {}
        for feedback in feedback_list:
            if feedback.article_id not in article_cache:
                article_cache[feedback.article_id] = self.repo.session.get(Article, feedback.article_id)

        # Collect ratings per topic (also track original topic names)
        topic_ratings: dict[str, list[int]] = defaultdict(list)
        topic_original_names: dict[str, str] = {}  # normalized -> original (first seen)

        for feedback in feedback_list:
            if feedback.rating is None:
                continue  # Skip unrated articles

            article = article_cache.get(feedback.article_id)
            if not article or not article.topics:
                continue

            for topic in article.topics:
                normalized = self._normalize_topic(topic)
                topic_ratings[normalized].append(feedback.rating)
                # Preserve first occurrence of original topic name
                if normalized not in topic_original_names:
                    topic_original_names[normalized] = topic

        # Compute statistics per topic
        stats = []
        for normalized_topic, ratings in topic_ratings.items():
            if not ratings:
                continue

            original_topic = topic_original_names.get(normalized_topic, normalized_topic)
            current_tier = self._get_tier_for_topic(original_topic, profile) if profile else None

            stats.append(TopicFeedbackStats(
                topic=original_topic,
                avg_rating=sum(ratings) / len(ratings),
                rating_count=len(ratings),
                current_tier=current_tier,
            ))

        # Sort by rating count (most data first)
        stats.sort(key=lambda s: s.rating_count, reverse=True)

        logger.info(f"Analyzed {len(stats)} topics from {len(feedback_list)} feedback entries")
        return stats

    def suggest_tier_changes(
        self,
        stats: list[TopicFeedbackStats],
        profile: UserProfile,
    ) -> list[TierChange]:
        """Generate tier change suggestions based on feedback statistics.

        Args:
            stats: Topic feedback statistics from analyze_feedback()
            profile: User profile with current interests

        Returns:
            List of suggested tier changes

        Raises:
            ValueError: If profile is None

        Rules:
        - Promote if avg_rating >= 4.0 AND count >= 3
        - Demote if avg_rating <= 2.0 AND count >= 3
        - No change if insufficient data or ambiguous rating
        """
        if profile is None:
            raise ValueError("UserProfile cannot be None")

        changes = []

        for stat in stats:
            # Skip if insufficient data
            if stat.rating_count < MIN_RATINGS_FOR_CHANGE:
                continue

            current_tier = stat.current_tier
            suggested_tier = None
            reason = ""

            # Check for promotion
            if stat.avg_rating >= PROMOTE_THRESHOLD:
                if current_tier is None:
                    # Not in interests - add as medium (conservative)
                    suggested_tier = "medium"
                    reason = f"New topic with high ratings ({stat.avg_rating:.1f}/5)"
                elif current_tier == "low":
                    suggested_tier = "medium"
                    reason = f"Consistently high ratings ({stat.avg_rating:.1f}/5)"
                elif current_tier == "medium":
                    suggested_tier = "high"
                    reason = f"Consistently high ratings ({stat.avg_rating:.1f}/5)"
                # Already high - no change

            # Check for demotion
            elif stat.avg_rating <= DEMOTE_THRESHOLD:
                if current_tier == "high":
                    suggested_tier = "medium"
                    reason = f"Consistently low ratings ({stat.avg_rating:.1f}/5)"
                elif current_tier == "medium":
                    suggested_tier = "low"
                    reason = f"Consistently low ratings ({stat.avg_rating:.1f}/5)"
                elif current_tier == "low":
                    # Consider removing entirely
                    suggested_tier = None
                    reason = f"Very low ratings ({stat.avg_rating:.1f}/5) - consider removing"
                # Not in interests - no demotion needed

            # Create change suggestion if applicable
            if suggested_tier is not None or (current_tier == "low" and stat.avg_rating <= DEMOTE_THRESHOLD):
                if suggested_tier is None and current_tier == "low":
                    # Special case: suggest removal
                    changes.append(TierChange(
                        topic=stat.topic,
                        from_tier=current_tier,
                        to_tier="remove",
                        reason=reason,
                        avg_rating=stat.avg_rating,
                        rating_count=stat.rating_count,
                    ))
                elif suggested_tier and suggested_tier != current_tier:
                    changes.append(TierChange(
                        topic=stat.topic,
                        from_tier=current_tier,
                        to_tier=suggested_tier,
                        reason=reason,
                        avg_rating=stat.avg_rating,
                        rating_count=stat.rating_count,
                    ))

        logger.info(f"Generated {len(changes)} tier change suggestions")
        return changes

    def apply_changes(
        self,
        changes: list[TierChange],
        profile: UserProfile,
    ) -> dict:
        """Apply tier changes to user profile.

        Args:
            changes: List of tier changes to apply
            profile: User profile to update

        Returns:
            Summary dict with counts of promotions, demotions, removals, additions
        """
        if not changes:
            return {"promotions": 0, "demotions": 0, "removals": 0, "additions": 0}

        # Work with a copy of interests
        interests = {
            "high": list(profile.interests.get("high", [])),
            "medium": list(profile.interests.get("medium", [])),
            "low": list(profile.interests.get("low", [])),
        }

        summary = {"promotions": 0, "demotions": 0, "removals": 0, "additions": 0}

        for change in changes:
            normalized = self._normalize_topic(change.topic)

            # Remove from current tier (if present)
            if change.from_tier and change.from_tier in interests:
                interests[change.from_tier] = [
                    t for t in interests[change.from_tier]
                    if self._normalize_topic(t) != normalized
                ]

            # Add to new tier (if not "remove")
            if change.to_tier == "remove":
                summary["removals"] += 1
            elif change.from_tier is None:
                # New topic
                interests[change.to_tier].append(change.topic)
                summary["additions"] += 1
            elif self.TIER_ORDER.index(change.to_tier) > self.TIER_ORDER.index(change.from_tier):
                # Promotion
                interests[change.to_tier].append(change.topic)
                summary["promotions"] += 1
            else:
                # Demotion
                interests[change.to_tier].append(change.topic)
                summary["demotions"] += 1

        # Update profile
        self.repo.update_user_interests(profile.user_id, interests)
        logger.info(f"Applied {len(changes)} tier changes: {summary}")

        return summary

    def explain_suggestions(self, changes: list[TierChange]) -> str:
        """Generate human-readable explanation of suggested changes.

        Args:
            changes: List of tier changes

        Returns:
            Formatted explanation string
        """
        if not changes:
            return "No tier changes suggested. Need more feedback data or ratings are mixed."

        lines = ["Suggested preference changes based on your feedback:\n"]

        promotions = [c for c in changes if c.from_tier and c.to_tier != "remove" and
                      self.TIER_ORDER.index(c.to_tier) > self.TIER_ORDER.index(c.from_tier)]
        demotions = [c for c in changes if c.from_tier and c.to_tier != "remove" and
                     self.TIER_ORDER.index(c.to_tier) < self.TIER_ORDER.index(c.from_tier)]
        additions = [c for c in changes if c.from_tier is None]
        removals = [c for c in changes if c.to_tier == "remove"]

        if promotions:
            lines.append("PROMOTIONS (topics you consistently liked):")
            for c in promotions:
                lines.append(f"  + {c.topic}: {c.from_tier.upper()} -> {c.to_tier.upper()}")
                lines.append(f"    ({c.avg_rating:.1f}/5 avg from {c.rating_count} ratings)")

        if demotions:
            lines.append("\nDEMOTIONS (topics you didn't enjoy):")
            for c in demotions:
                lines.append(f"  - {c.topic}: {c.from_tier.upper()} -> {c.to_tier.upper()}")
                lines.append(f"    ({c.avg_rating:.1f}/5 avg from {c.rating_count} ratings)")

        if additions:
            lines.append("\nNEW TOPICS (discovered from your high ratings):")
            for c in additions:
                lines.append(f"  * {c.topic} -> {c.to_tier.upper()}")
                lines.append(f"    ({c.avg_rating:.1f}/5 avg from {c.rating_count} ratings)")

        if removals:
            lines.append("\nREMOVALS (topics to consider dropping):")
            for c in removals:
                lines.append(f"  x {c.topic}")
                lines.append(f"    ({c.avg_rating:.1f}/5 avg from {c.rating_count} ratings)")

        return "\n".join(lines)


def run_preference_learning(
    repo: NewsletterRepository,
    user_id: str = "default_user",
    auto_apply: bool = False,
) -> bool:
    """Run interactive preference learning session.

    Analyzes user feedback, suggests tier changes, and optionally applies them.

    Args:
        repo: NewsletterRepository instance
        user_id: User identifier
        auto_apply: If True, apply changes without confirmation

    Returns:
        True if completed successfully, False if cancelled or error
    """
    # Check user profile exists
    profile = repo.get_user_profile(user_id)
    if not profile:
        print("\n  No user profile found.")
        print("  Run --onboarding first to set up your preferences.")
        return False

    if not profile.onboarding_completed:
        print("\n  Onboarding not completed.")
        print("  Run --onboarding to finish setting up your preferences.")
        return False

    print("\n" + "=" * 70)
    print("  Preference Learning")
    print("=" * 70)
    print("\n  Analyzing your feedback to improve recommendations...")

    # Initialize learner and analyze feedback
    learner = PreferenceLearner(repo)
    stats = learner.analyze_feedback(user_id)

    if not stats:
        print("\n  No rated articles found.")
        print("  Use --recommend to rate some articles first.")
        return True

    # Show feedback summary
    print(f"\n  Analyzed {len(stats)} topics from your ratings.")
    print("\n  Top topics by rating count:")
    for stat in stats[:5]:
        tier_str = f" [{stat.current_tier.upper()}]" if stat.current_tier else ""
        print(f"    - {stat.topic}{tier_str}: {stat.avg_rating:.1f}/5 ({stat.rating_count} ratings)")

    # Generate suggestions
    changes = learner.suggest_tier_changes(stats, profile)

    if not changes:
        print("\n  No changes suggested.")
        print("  Your preferences seem well-aligned with your ratings,")
        print("  or there isn't enough data yet (need 3+ ratings per topic).")
        return True

    # Show suggestions
    print("\n" + learner.explain_suggestions(changes))

    # Apply changes
    if auto_apply:
        print("\n  Applying changes automatically...")
        summary = learner.apply_changes(changes, profile)
    else:
        print("\n  Would you like to apply these changes? [y/N]: ", end="")
        try:
            response = input().strip().lower()
            if response in ("y", "yes"):
                summary = learner.apply_changes(changes, profile)
                print("\n  Changes applied successfully!")
                print(f"    Promotions: {summary['promotions']}")
                print(f"    Demotions: {summary['demotions']}")
                print(f"    Additions: {summary['additions']}")
                print(f"    Removals: {summary['removals']}")
            else:
                print("\n  Changes not applied.")
                return True
        except (KeyboardInterrupt, EOFError):
            print("\n\n  Cancelled.")
            return False

    print("\n  Preference learning complete!")
    print("  Run --recommend to see updated recommendations.")
    return True
