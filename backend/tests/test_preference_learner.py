"""Tests for the preference learning module.

Tests cover:
- Feedback analysis and topic statistics
- Tier change suggestions (promotions, demotions)
- Change application to user profile
- Edge cases and thresholds
"""

import pytest
from unittest.mock import patch
from datetime import datetime, timezone

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.storage.models import Base, Article, UserProfile, ArticleFeedback, Newsletter
from src.storage.repository import NewsletterRepository
from src.personalization.preference_learner import (
    PreferenceLearner,
    TopicFeedbackStats,
    TierChange,
    run_preference_learning,
    MIN_RATINGS_FOR_CHANGE,
    PROMOTE_THRESHOLD,
    DEMOTE_THRESHOLD,
)


# Fixtures


@pytest.fixture
def db_session():
    """Create in-memory database session for testing."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()
    engine.dispose()


@pytest.fixture
def repo(db_session):
    """Create repository with test session."""
    return NewsletterRepository(db_session)


@pytest.fixture
def newsletter(db_session):
    """Create sample newsletter for FK requirements."""
    nl = Newsletter(
        message_id="test-newsletter-001",
        sender="test@example.com",
        subject="Test Newsletter",
        received_date=datetime.now(timezone.utc),
    )
    db_session.add(nl)
    db_session.commit()
    return nl


@pytest.fixture
def onboarded_profile(repo):
    """Create onboarded user profile with tiered interests."""
    return repo.create_user_profile(
        user_id="default_user",
        interests={
            "high": ["AI & Machine Learning"],
            "medium": ["Software Development / Programming", "Cloud & DevOps (AWS, Azure, GCP)"],
            "low": ["Blockchain / Web3"],
        },
        onboarding_completed=True,
    )


@pytest.fixture
def learner(repo):
    """Create PreferenceLearner instance."""
    return PreferenceLearner(repo)


# Helper to create articles and feedback


def create_article_with_feedback(db_session, repo, newsletter, title, topics, rating, count=1):
    """Helper to create an article and multiple feedbacks."""
    article = Article(
        newsletter_id=newsletter.id,
        title=title,
        topics=topics,
        relevance_score=50.0,
    )
    db_session.add(article)
    db_session.commit()

    for _ in range(count):
        repo.save_feedback(article_id=article.id, rating=rating, user_id="default_user")

    return article


# Unit Tests


class TestAnalyzeFeedback:
    """Tests for analyze_feedback method."""

    def test_no_feedback(self, learner, onboarded_profile):
        """Test with no feedback data."""
        stats = learner.analyze_feedback("default_user")
        assert stats == []

    def test_single_topic_feedback(self, learner, repo, db_session, newsletter, onboarded_profile):
        """Test analyzing feedback for a single topic."""
        create_article_with_feedback(
            db_session, repo, newsletter,
            "AI Article", ["AI & Machine Learning"], 5, count=3
        )

        stats = learner.analyze_feedback("default_user")

        assert len(stats) == 1
        assert stats[0].topic == "AI & Machine Learning"
        assert stats[0].avg_rating == 5.0
        assert stats[0].rating_count == 3
        assert stats[0].current_tier == "high"

    def test_multiple_topics_feedback(self, learner, repo, db_session, newsletter, onboarded_profile):
        """Test analyzing feedback across multiple topics."""
        create_article_with_feedback(
            db_session, repo, newsletter,
            "AI Article", ["AI & Machine Learning"], 5, count=3
        )
        create_article_with_feedback(
            db_session, repo, newsletter,
            "Cloud Article", ["Cloud & DevOps (AWS, Azure, GCP)"], 2, count=3
        )

        stats = learner.analyze_feedback("default_user")

        assert len(stats) == 2
        # Sorted by rating count (equal here, so either order is fine)
        topics = {s.topic for s in stats}
        assert "AI & Machine Learning" in topics
        assert "Cloud & DevOps (AWS, Azure, GCP)" in topics

    def test_skipped_ratings_ignored(self, learner, repo, db_session, newsletter, onboarded_profile):
        """Test that skipped (None) ratings are ignored."""
        article = Article(
            newsletter_id=newsletter.id,
            title="Skipped Article",
            topics=["AI & Machine Learning"],
            relevance_score=50.0,
        )
        db_session.add(article)
        db_session.commit()

        # Add a skipped feedback
        repo.save_feedback(article_id=article.id, rating=None, user_id="default_user")

        stats = learner.analyze_feedback("default_user")
        assert stats == []

    def test_topic_not_in_interests(self, learner, repo, db_session, newsletter, onboarded_profile):
        """Test topic that's not in user's interests."""
        create_article_with_feedback(
            db_session, repo, newsletter,
            "New Topic Article", ["Mobile Development"], 4, count=3
        )

        stats = learner.analyze_feedback("default_user")

        assert len(stats) == 1
        assert stats[0].topic == "Mobile Development"
        assert stats[0].current_tier is None  # Not in interests


class TestSuggestTierChanges:
    """Tests for suggest_tier_changes method."""

    def test_no_changes_insufficient_data(self, learner, onboarded_profile):
        """Test no suggestions when data is insufficient."""
        stats = [
            TopicFeedbackStats(
                topic="AI & Machine Learning",
                avg_rating=5.0,
                rating_count=2,  # Less than MIN_RATINGS_FOR_CHANGE
                current_tier="high",
            )
        ]

        changes = learner.suggest_tier_changes(stats, onboarded_profile)
        assert changes == []

    def test_no_changes_ambiguous_rating(self, learner, onboarded_profile):
        """Test no suggestions when rating is ambiguous."""
        stats = [
            TopicFeedbackStats(
                topic="AI & Machine Learning",
                avg_rating=3.0,  # Between DEMOTE and PROMOTE thresholds
                rating_count=5,
                current_tier="high",
            )
        ]

        changes = learner.suggest_tier_changes(stats, onboarded_profile)
        assert changes == []

    def test_promote_low_to_medium(self, learner, onboarded_profile):
        """Test promotion from low to medium tier."""
        stats = [
            TopicFeedbackStats(
                topic="Blockchain / Web3",
                avg_rating=4.5,
                rating_count=3,
                current_tier="low",
            )
        ]

        changes = learner.suggest_tier_changes(stats, onboarded_profile)

        assert len(changes) == 1
        assert changes[0].topic == "Blockchain / Web3"
        assert changes[0].from_tier == "low"
        assert changes[0].to_tier == "medium"

    def test_promote_medium_to_high(self, learner, onboarded_profile):
        """Test promotion from medium to high tier."""
        stats = [
            TopicFeedbackStats(
                topic="Software Development / Programming",
                avg_rating=4.2,
                rating_count=4,
                current_tier="medium",
            )
        ]

        changes = learner.suggest_tier_changes(stats, onboarded_profile)

        assert len(changes) == 1
        assert changes[0].from_tier == "medium"
        assert changes[0].to_tier == "high"

    def test_no_promote_already_high(self, learner, onboarded_profile):
        """Test no promotion when already at high tier."""
        stats = [
            TopicFeedbackStats(
                topic="AI & Machine Learning",
                avg_rating=5.0,
                rating_count=10,
                current_tier="high",
            )
        ]

        changes = learner.suggest_tier_changes(stats, onboarded_profile)
        assert changes == []

    def test_demote_high_to_medium(self, learner, onboarded_profile):
        """Test demotion from high to medium tier."""
        stats = [
            TopicFeedbackStats(
                topic="AI & Machine Learning",
                avg_rating=1.5,
                rating_count=3,
                current_tier="high",
            )
        ]

        changes = learner.suggest_tier_changes(stats, onboarded_profile)

        assert len(changes) == 1
        assert changes[0].from_tier == "high"
        assert changes[0].to_tier == "medium"

    def test_demote_medium_to_low(self, learner, onboarded_profile):
        """Test demotion from medium to low tier."""
        stats = [
            TopicFeedbackStats(
                topic="Cloud & DevOps (AWS, Azure, GCP)",
                avg_rating=1.8,
                rating_count=5,
                current_tier="medium",
            )
        ]

        changes = learner.suggest_tier_changes(stats, onboarded_profile)

        assert len(changes) == 1
        assert changes[0].from_tier == "medium"
        assert changes[0].to_tier == "low"

    def test_suggest_removal_from_low(self, learner, onboarded_profile):
        """Test suggesting removal when low tier topic is rated very low."""
        stats = [
            TopicFeedbackStats(
                topic="Blockchain / Web3",
                avg_rating=1.2,
                rating_count=4,
                current_tier="low",
            )
        ]

        changes = learner.suggest_tier_changes(stats, onboarded_profile)

        assert len(changes) == 1
        assert changes[0].from_tier == "low"
        assert changes[0].to_tier == "remove"

    def test_add_new_topic(self, learner, onboarded_profile):
        """Test suggesting addition of new topic not in interests."""
        stats = [
            TopicFeedbackStats(
                topic="Mobile Development",
                avg_rating=4.7,
                rating_count=3,
                current_tier=None,  # Not in interests
            )
        ]

        changes = learner.suggest_tier_changes(stats, onboarded_profile)

        assert len(changes) == 1
        assert changes[0].from_tier is None
        assert changes[0].to_tier == "medium"  # Conservative default

    def test_none_profile_raises_error(self, learner):
        """Test that None profile raises ValueError."""
        stats = [
            TopicFeedbackStats(
                topic="AI & Machine Learning",
                avg_rating=4.5,
                rating_count=3,
                current_tier="high",
            )
        ]

        with pytest.raises(ValueError, match="UserProfile cannot be None"):
            learner.suggest_tier_changes(stats, None)


class TestApplyChanges:
    """Tests for apply_changes method."""

    def test_apply_promotion(self, learner, repo, onboarded_profile):
        """Test applying a promotion."""
        changes = [
            TierChange(
                topic="Blockchain / Web3",
                from_tier="low",
                to_tier="medium",
                reason="High ratings",
                avg_rating=4.5,
                rating_count=3,
            )
        ]

        summary = learner.apply_changes(changes, onboarded_profile)

        assert summary["promotions"] == 1
        assert summary["demotions"] == 0

        # Verify profile updated
        profile = repo.get_user_profile("default_user")
        assert "Blockchain / Web3" not in profile.interests["low"]
        assert "Blockchain / Web3" in profile.interests["medium"]

    def test_apply_demotion(self, learner, repo, onboarded_profile):
        """Test applying a demotion."""
        changes = [
            TierChange(
                topic="AI & Machine Learning",
                from_tier="high",
                to_tier="medium",
                reason="Low ratings",
                avg_rating=1.5,
                rating_count=3,
            )
        ]

        summary = learner.apply_changes(changes, onboarded_profile)

        assert summary["demotions"] == 1
        assert summary["promotions"] == 0

        # Verify profile updated
        profile = repo.get_user_profile("default_user")
        assert "AI & Machine Learning" not in profile.interests["high"]
        assert "AI & Machine Learning" in profile.interests["medium"]

    def test_apply_addition(self, learner, repo, onboarded_profile):
        """Test applying a new topic addition."""
        changes = [
            TierChange(
                topic="Mobile Development",
                from_tier=None,
                to_tier="medium",
                reason="New topic with high ratings",
                avg_rating=4.5,
                rating_count=3,
            )
        ]

        summary = learner.apply_changes(changes, onboarded_profile)

        assert summary["additions"] == 1

        # Verify profile updated
        profile = repo.get_user_profile("default_user")
        assert "Mobile Development" in profile.interests["medium"]

    def test_apply_removal(self, learner, repo, onboarded_profile):
        """Test applying a topic removal."""
        changes = [
            TierChange(
                topic="Blockchain / Web3",
                from_tier="low",
                to_tier="remove",
                reason="Very low ratings",
                avg_rating=1.2,
                rating_count=4,
            )
        ]

        summary = learner.apply_changes(changes, onboarded_profile)

        assert summary["removals"] == 1

        # Verify profile updated
        profile = repo.get_user_profile("default_user")
        assert "Blockchain / Web3" not in profile.interests["low"]

    def test_apply_no_changes(self, learner, repo, onboarded_profile):
        """Test applying empty changes list."""
        summary = learner.apply_changes([], onboarded_profile)

        assert summary["promotions"] == 0
        assert summary["demotions"] == 0
        assert summary["additions"] == 0
        assert summary["removals"] == 0


class TestExplainSuggestions:
    """Tests for explain_suggestions method."""

    def test_no_changes_message(self, learner):
        """Test message when no changes suggested."""
        explanation = learner.explain_suggestions([])
        assert "No tier changes suggested" in explanation

    def test_promotion_explanation(self, learner):
        """Test explanation includes promotions."""
        changes = [
            TierChange(
                topic="Blockchain / Web3",
                from_tier="low",
                to_tier="medium",
                reason="High ratings",
                avg_rating=4.5,
                rating_count=3,
            )
        ]

        explanation = learner.explain_suggestions(changes)

        assert "PROMOTIONS" in explanation
        assert "Blockchain / Web3" in explanation
        assert "LOW -> MEDIUM" in explanation

    def test_demotion_explanation(self, learner):
        """Test explanation includes demotions."""
        changes = [
            TierChange(
                topic="AI & Machine Learning",
                from_tier="high",
                to_tier="medium",
                reason="Low ratings",
                avg_rating=1.5,
                rating_count=3,
            )
        ]

        explanation = learner.explain_suggestions(changes)

        assert "DEMOTIONS" in explanation
        assert "AI & Machine Learning" in explanation
        assert "HIGH -> MEDIUM" in explanation


class TestRunPreferenceLearning:
    """Tests for run_preference_learning function."""

    def test_no_profile(self, repo, capsys):
        """Test handles missing profile."""
        result = run_preference_learning(repo)

        assert result is False
        captured = capsys.readouterr()
        assert "No user profile" in captured.out

    def test_not_onboarded(self, repo, capsys):
        """Test handles incomplete onboarding."""
        repo.create_user_profile(
            interests={"high": [], "medium": [], "low": []},
            onboarding_completed=False,
        )

        result = run_preference_learning(repo)

        assert result is False
        captured = capsys.readouterr()
        assert "Onboarding not completed" in captured.out

    def test_no_feedback(self, repo, onboarded_profile, capsys):
        """Test handles no feedback data."""
        result = run_preference_learning(repo)

        assert result is True
        captured = capsys.readouterr()
        assert "No rated articles" in captured.out

    def test_auto_apply(self, repo, db_session, newsletter, onboarded_profile, capsys):
        """Test auto-apply mode."""
        # Create feedback that triggers a promotion
        create_article_with_feedback(
            db_session, repo, newsletter,
            "Blockchain Article", ["Blockchain / Web3"], 5, count=3
        )

        result = run_preference_learning(repo, auto_apply=True)

        assert result is True
        captured = capsys.readouterr()
        assert "Applying changes automatically" in captured.out

    def test_user_declines_changes(self, repo, db_session, newsletter, onboarded_profile, capsys):
        """Test user declining changes."""
        create_article_with_feedback(
            db_session, repo, newsletter,
            "Blockchain Article", ["Blockchain / Web3"], 5, count=3
        )

        with patch("builtins.input", return_value="n"):
            result = run_preference_learning(repo)

        assert result is True
        captured = capsys.readouterr()
        assert "Changes not applied" in captured.out

    def test_user_accepts_changes(self, repo, db_session, newsletter, onboarded_profile, capsys):
        """Test user accepting changes."""
        create_article_with_feedback(
            db_session, repo, newsletter,
            "Blockchain Article", ["Blockchain / Web3"], 5, count=3
        )

        with patch("builtins.input", return_value="y"):
            result = run_preference_learning(repo)

        assert result is True
        captured = capsys.readouterr()
        assert "Changes applied successfully" in captured.out

    def test_keyboard_interrupt(self, repo, db_session, newsletter, onboarded_profile, capsys):
        """Test handling KeyboardInterrupt."""
        create_article_with_feedback(
            db_session, repo, newsletter,
            "Blockchain Article", ["Blockchain / Web3"], 5, count=3
        )

        with patch("builtins.input", side_effect=KeyboardInterrupt):
            result = run_preference_learning(repo)

        assert result is False
        captured = capsys.readouterr()
        assert "Cancelled" in captured.out
