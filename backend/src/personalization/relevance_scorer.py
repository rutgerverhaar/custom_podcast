"""Semantic matching and relevance scoring for article recommendations.

Computes relevance scores (0-100) by matching article topics with user interests.
"""

from typing import Optional
from loguru import logger

from ..storage.models import Article, UserProfile


class RelevanceScorer:
    """Calculate article relevance based on user preferences.

    Scoring Algorithm:
    - HIGH tier topics: +50 points per match
    - MEDIUM tier topics: +30 points per match
    - LOW tier topics: +15 points per match
    - Score capped at 100

    Examples:
        >>> scorer = RelevanceScorer()
        >>> profile = UserProfile(interests={
        ...     "high": ["AI & Machine Learning"],
        ...     "medium": ["Python"],
        ...     "low": ["Cloud"]
        ... })
        >>> article = Article(topics=["AI & Machine Learning", "Python"])
        >>> score = scorer.calculate_score(article, profile)
        >>> # 50 (HIGH match) + 30 (MEDIUM match) = 80
    """

    # Tier weights for scoring
    TIER_WEIGHTS = {
        "high": 50,
        "medium": 30,
        "low": 15,
    }

    # Maximum possible score
    MAX_SCORE = 100.0

    def __init__(self):
        """Initialize relevance scorer."""
        logger.debug("RelevanceScorer initialized")

    def calculate_score(
        self,
        article: Article,
        user_profile: UserProfile,
    ) -> float:
        """Calculate relevance score for an article based on user interests.

        Args:
            article: Article object with topics list
            user_profile: UserProfile object with interests dict

        Returns:
            Relevance score (0.0-100.0)

        Example:
            >>> scorer = RelevanceScorer()
            >>> score = scorer.calculate_score(article, profile)
            >>> print(f"Relevance: {score:.1f}%")
        """
        if not article.topics:
            logger.debug(f"Article {article.id} has no topics, score=0")
            return 0.0

        if not user_profile.interests:
            logger.warning(f"User {user_profile.user_id} has empty interests, score=0")
            return 0.0

        score = 0.0
        matches = []

        # Check each tier for matching topics
        for tier, weight in self.TIER_WEIGHTS.items():
            tier_topics = user_profile.interests.get(tier, [])

            for topic in article.topics:
                if topic in tier_topics:
                    score += weight
                    matches.append(f"{topic} ({tier.upper()})")

        # Cap at maximum score
        score = min(score, self.MAX_SCORE)

        if matches:
            logger.debug(
                f"Article '{article.title[:50]}...' scored {score:.1f} "
                f"| Matches: {', '.join(matches)}"
            )
        else:
            logger.debug(f"Article '{article.title[:50]}...' scored 0 (no matches)")

        return score

    def score_multiple_articles(
        self,
        articles: list[Article],
        user_profile: UserProfile,
    ) -> dict[int, float]:
        """Score multiple articles at once.

        Args:
            articles: List of Article objects
            user_profile: UserProfile object

        Returns:
            Dictionary mapping article_id -> score

        Example:
            >>> scores = scorer.score_multiple_articles(articles, profile)
            >>> for article_id, score in scores.items():
            ...     print(f"Article {article_id}: {score:.1f}")
        """
        scores = {}

        for article in articles:
            score = self.calculate_score(article, user_profile)
            scores[article.id] = score

        logger.info(
            f"Scored {len(articles)} articles for user {user_profile.user_id} "
            f"| Avg: {sum(scores.values()) / len(scores) if scores else 0:.1f}"
        )

        return scores

    def get_tier_for_topic(
        self,
        topic: str,
        user_profile: UserProfile,
    ) -> Optional[str]:
        """Find which tier a topic belongs to in user interests.

        Args:
            topic: Topic string to search for
            user_profile: UserProfile object

        Returns:
            Tier name ("high", "medium", "low") or None if not found

        Example:
            >>> tier = scorer.get_tier_for_topic("AI & Machine Learning", profile)
            >>> print(tier)  # "high"
        """
        for tier, topics in user_profile.interests.items():
            if topic in topics:
                return tier

        return None

    def explain_score(
        self,
        article: Article,
        user_profile: UserProfile,
    ) -> str:
        """Generate human-readable explanation of relevance score.

        Args:
            article: Article object
            user_profile: UserProfile object

        Returns:
            Formatted explanation string

        Example:
            >>> explanation = scorer.explain_score(article, profile)
            >>> print(explanation)
            Relevance: 80/100
            - AI & Machine Learning (HIGH): +50
            - Python (MEDIUM): +30
        """
        if not article.topics:
            return "Relevance: 0/100\nNo topics found"

        score = 0.0
        lines = []

        for tier, weight in self.TIER_WEIGHTS.items():
            tier_topics = user_profile.interests.get(tier, [])

            for topic in article.topics:
                if topic in tier_topics:
                    score += weight
                    lines.append(f"- {topic} ({tier.upper()}): +{weight}")

        score = min(score, self.MAX_SCORE)

        if not lines:
            return f"Relevance: 0/100\nNo matches with your interests"

        header = f"Relevance: {score:.0f}/100"
        return header + "\n" + "\n".join(lines)
