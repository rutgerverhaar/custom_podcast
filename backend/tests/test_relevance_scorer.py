"""Tests for relevance scoring system (Phase 8D)."""

import pytest
from src.personalization.relevance_scorer import RelevanceScorer
from src.storage.models import Article, UserProfile


class TestRelevanceScorer:
    """Test relevance score calculations."""

    def test_scorer_initialization(self):
        """Test scorer can be initialized."""
        scorer = RelevanceScorer()
        assert scorer is not None
        assert scorer.MAX_SCORE == 100.0
        assert scorer.TIER_WEIGHTS["high"] == 50
        assert scorer.TIER_WEIGHTS["medium"] == 30
        assert scorer.TIER_WEIGHTS["low"] == 15

    def test_none_article_raises_error(self):
        """Test that None article raises ValueError."""
        scorer = RelevanceScorer()
        profile = UserProfile(
            user_id="test_user",
            interests={"high": ["AI"], "medium": [], "low": []},
        )

        with pytest.raises(ValueError, match="Article cannot be None"):
            scorer.calculate_score(None, profile)

    def test_none_profile_raises_error(self):
        """Test that None profile raises ValueError."""
        scorer = RelevanceScorer()
        article = Article(
            id=1,
            newsletter_id=1,
            title="Test",
            topics=["AI"],
        )

        with pytest.raises(ValueError, match="UserProfile cannot be None"):
            scorer.calculate_score(article, None)

    def test_single_high_match(self):
        """Test article with one HIGH tier topic match."""
        scorer = RelevanceScorer()

        profile = UserProfile(
            user_id="test_user",
            interests={
                "high": ["AI & Machine Learning"],
                "medium": [],
                "low": [],
            },
        )

        article = Article(
            id=1,
            newsletter_id=1,
            title="GPT-5 Released",
            topics=["AI & Machine Learning"],
        )

        score = scorer.calculate_score(article, profile)
        assert score == 50.0

    def test_multiple_tier_matches(self):
        """Test article matching topics across multiple tiers."""
        scorer = RelevanceScorer()

        profile = UserProfile(
            user_id="test_user",
            interests={
                "high": ["AI & Machine Learning"],
                "medium": ["Software Development / Programming"],
                "low": ["Cloud & DevOps (AWS, Azure, GCP)"],
            },
        )

        article = Article(
            id=1,
            newsletter_id=1,
            title="AI Development Best Practices",
            topics=[
                "AI & Machine Learning",
                "Software Development / Programming",
                "Cloud & DevOps (AWS, Azure, GCP)",
            ],
        )

        score = scorer.calculate_score(article, profile)
        # 50 (high) + 30 (medium) + 15 (low) = 95
        assert score == 95.0

    def test_score_capped_at_100(self):
        """Test that scores are capped at 100."""
        scorer = RelevanceScorer()

        # Create profile with multiple HIGH tier topics
        profile = UserProfile(
            user_id="test_user",
            interests={
                "high": [
                    "AI & Machine Learning",
                    "Software Development / Programming",
                    "Data Science & Analytics",
                ],
                "medium": [],
                "low": [],
            },
        )

        # Article matching all 3 HIGH topics = 150 points, should cap at 100
        article = Article(
            id=1,
            newsletter_id=1,
            title="AI + Software + Data Science",
            topics=[
                "AI & Machine Learning",
                "Software Development / Programming",
                "Data Science & Analytics",
            ],
        )

        score = scorer.calculate_score(article, profile)
        assert score == 100.0

    def test_no_matches(self):
        """Test article with no matching topics."""
        scorer = RelevanceScorer()

        profile = UserProfile(
            user_id="test_user",
            interests={
                "high": ["AI & Machine Learning"],
                "medium": [],
                "low": [],
            },
        )

        article = Article(
            id=1,
            newsletter_id=1,
            title="Blockchain News",
            topics=["Blockchain / Web3"],
        )

        score = scorer.calculate_score(article, profile)
        assert score == 0.0

    def test_empty_article_topics(self):
        """Test article with no topics."""
        scorer = RelevanceScorer()

        profile = UserProfile(
            user_id="test_user",
            interests={
                "high": ["AI & Machine Learning"],
                "medium": [],
                "low": [],
            },
        )

        article = Article(
            id=1,
            newsletter_id=1,
            title="Test Article",
            topics=[],
        )

        score = scorer.calculate_score(article, profile)
        assert score == 0.0

    def test_empty_user_interests(self):
        """Test user with no interests."""
        scorer = RelevanceScorer()

        profile = UserProfile(
            user_id="test_user",
            interests={"high": [], "medium": [], "low": []},
        )

        article = Article(
            id=1,
            newsletter_id=1,
            title="AI News",
            topics=["AI & Machine Learning"],
        )

        score = scorer.calculate_score(article, profile)
        assert score == 0.0

    def test_partial_topic_match(self):
        """Test that partial string matches don't count (exact match only)."""
        scorer = RelevanceScorer()

        profile = UserProfile(
            user_id="test_user",
            interests={
                "high": ["AI & Machine Learning"],
                "medium": [],
                "low": [],
            },
        )

        # Topic "AI" != "AI & Machine Learning"
        article = Article(
            id=1,
            newsletter_id=1,
            title="AI Article",
            topics=["AI"],  # Not exact match
        )

        score = scorer.calculate_score(article, profile)
        assert score == 0.0

    def test_case_insensitive_matching(self):
        """Test that topic matching is case-insensitive."""
        scorer = RelevanceScorer()

        profile = UserProfile(
            user_id="test_user",
            interests={
                "high": ["AI & Machine Learning"],
                "medium": ["Software Development / Programming"],
                "low": [],
            },
        )

        # Article with lowercase topics should still match
        article = Article(
            id=1,
            newsletter_id=1,
            title="AI Article",
            topics=["ai & machine learning", "SOFTWARE DEVELOPMENT / PROGRAMMING"],
        )

        score = scorer.calculate_score(article, profile)
        # Should match both: 50 (HIGH) + 30 (MEDIUM) = 80
        assert score == 80.0

    def test_case_insensitive_get_tier(self):
        """Test that get_tier_for_topic is case-insensitive."""
        scorer = RelevanceScorer()

        profile = UserProfile(
            user_id="test_user",
            interests={
                "high": ["AI & Machine Learning"],
                "medium": [],
                "low": [],
            },
        )

        # Different case variations should all find the tier
        assert scorer.get_tier_for_topic("AI & Machine Learning", profile) == "high"
        assert scorer.get_tier_for_topic("ai & machine learning", profile) == "high"
        assert scorer.get_tier_for_topic("AI & MACHINE LEARNING", profile) == "high"

    def test_score_multiple_articles(self):
        """Test scoring multiple articles at once."""
        scorer = RelevanceScorer()

        profile = UserProfile(
            user_id="test_user",
            interests={
                "high": ["AI & Machine Learning"],
                "medium": ["Software Development / Programming"],
                "low": [],
            },
        )

        articles = [
            Article(
                id=1,
                newsletter_id=1,
                title="AI News",
                topics=["AI & Machine Learning"],
            ),
            Article(
                id=2,
                newsletter_id=1,
                title="Python Tutorial",
                topics=["Software Development / Programming"],
            ),
            Article(
                id=3,
                newsletter_id=1,
                title="Blockchain",
                topics=["Blockchain / Web3"],
            ),
        ]

        scores = scorer.score_multiple_articles(articles, profile)

        assert len(scores) == 3
        assert scores[1] == 50.0  # HIGH match
        assert scores[2] == 30.0  # MEDIUM match
        assert scores[3] == 0.0  # No match

    def test_get_tier_for_topic(self):
        """Test finding which tier a topic belongs to."""
        scorer = RelevanceScorer()

        profile = UserProfile(
            user_id="test_user",
            interests={
                "high": ["AI & Machine Learning"],
                "medium": ["Software Development / Programming"],
                "low": ["Cloud & DevOps (AWS, Azure, GCP)"],
            },
        )

        assert scorer.get_tier_for_topic("AI & Machine Learning", profile) == "high"
        assert (
            scorer.get_tier_for_topic("Software Development / Programming", profile)
            == "medium"
        )
        assert (
            scorer.get_tier_for_topic("Cloud & DevOps (AWS, Azure, GCP)", profile)
            == "low"
        )
        assert scorer.get_tier_for_topic("Blockchain / Web3", profile) is None

    def test_explain_score_with_matches(self):
        """Test score explanation with topic matches."""
        scorer = RelevanceScorer()

        profile = UserProfile(
            user_id="test_user",
            interests={
                "high": ["AI & Machine Learning"],
                "medium": ["Software Development / Programming"],
                "low": [],
            },
        )

        article = Article(
            id=1,
            newsletter_id=1,
            title="AI Development",
            topics=["AI & Machine Learning", "Software Development / Programming"],
        )

        explanation = scorer.explain_score(article, profile)

        assert "80/100" in explanation
        assert "AI & Machine Learning (HIGH): +50" in explanation
        assert "Software Development / Programming (MEDIUM): +30" in explanation

    def test_explain_score_no_matches(self):
        """Test score explanation with no matches."""
        scorer = RelevanceScorer()

        profile = UserProfile(
            user_id="test_user",
            interests={
                "high": ["AI & Machine Learning"],
                "medium": [],
                "low": [],
            },
        )

        article = Article(
            id=1,
            newsletter_id=1,
            title="Blockchain News",
            topics=["Blockchain / Web3"],
        )

        explanation = scorer.explain_score(article, profile)

        assert "0/100" in explanation
        assert "No matches with your interests" in explanation

    def test_explain_score_no_topics(self):
        """Test score explanation for article with no topics."""
        scorer = RelevanceScorer()

        profile = UserProfile(
            user_id="test_user",
            interests={
                "high": ["AI & Machine Learning"],
                "medium": [],
                "low": [],
            },
        )

        article = Article(
            id=1,
            newsletter_id=1,
            title="Test",
            topics=[],
        )

        explanation = scorer.explain_score(article, profile)

        assert "0/100" in explanation
        assert "No topics found" in explanation

    def test_duplicate_topics_deduplicated(self):
        """Test that duplicate topics in article are deduplicated before scoring."""
        scorer = RelevanceScorer()

        profile = UserProfile(
            user_id="test_user",
            interests={
                "high": ["AI & Machine Learning"],
                "medium": [],
                "low": [],
            },
        )

        # Article with duplicate topic - should be counted only once
        article = Article(
            id=1,
            newsletter_id=1,
            title="AI News",
            topics=["AI & Machine Learning", "AI & Machine Learning"],
        )

        score = scorer.calculate_score(article, profile)
        # Should be 50 (not 100) - each unique topic counts once
        assert score == 50.0

    def test_different_tier_weights(self):
        """Test that different tiers contribute correct weights."""
        scorer = RelevanceScorer()

        profile = UserProfile(
            user_id="test_user",
            interests={
                "high": ["Topic A"],
                "medium": ["Topic B"],
                "low": ["Topic C"],
            },
        )

        # Test HIGH tier
        article_high = Article(
            id=1, newsletter_id=1, title="Test", topics=["Topic A"]
        )
        assert scorer.calculate_score(article_high, profile) == 50.0

        # Test MEDIUM tier
        article_medium = Article(
            id=2, newsletter_id=1, title="Test", topics=["Topic B"]
        )
        assert scorer.calculate_score(article_medium, profile) == 30.0

        # Test LOW tier
        article_low = Article(
            id=3, newsletter_id=1, title="Test", topics=["Topic C"]
        )
        assert scorer.calculate_score(article_low, profile) == 15.0

    def test_score_multiple_articles_average_calculation(self):
        """Test that score_multiple_articles calculates average correctly."""
        scorer = RelevanceScorer()

        profile = UserProfile(
            user_id="test_user",
            interests={
                "high": ["AI & Machine Learning"],
                "medium": [],
                "low": [],
            },
        )

        articles = [
            Article(
                id=1,
                newsletter_id=1,
                title="AI News",
                topics=["AI & Machine Learning"],
            ),  # 50
            Article(
                id=2,
                newsletter_id=1,
                title="Other News",
                topics=["Blockchain / Web3"],
            ),  # 0
        ]

        scores = scorer.score_multiple_articles(articles, profile)

        # Average should be (50 + 0) / 2 = 25.0
        avg = sum(scores.values()) / len(scores)
        assert avg == 25.0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
