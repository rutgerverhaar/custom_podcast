"""Integration tests for relevance scoring with database (Phase 8D)."""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.storage.models import Base, Newsletter, UserProfile, Article
from src.storage.repository import NewsletterRepository
from src.personalization.relevance_scorer import RelevanceScorer
from datetime import datetime, timezone


@pytest.fixture
def db_session():
    """Create an in-memory database for testing."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()
    engine.dispose()


@pytest.fixture
def repo(db_session):
    """Create repository instance."""
    return NewsletterRepository(db_session)


@pytest.fixture
def scorer():
    """Create scorer instance."""
    return RelevanceScorer()


class TestRelevanceIntegration:
    """Test relevance scoring integrated with database."""

    def test_score_articles_workflow(self, repo, scorer):
        """Test full workflow: create profile, articles, score them."""
        # 1. Create user profile
        profile = repo.create_user_profile(
            user_id="test_user",
            interests={
                "high": ["AI & Machine Learning"],
                "medium": ["Software Development / Programming"],
                "low": ["Cloud & DevOps (AWS, Azure, GCP)"],
            },
            onboarding_completed=True,
        )

        # 2. Create newsletter
        newsletter = repo.save_newsletter(
            message_id="msg_001",
            sender="newsletter@example.com",
            subject="Tech Weekly",
            received_date=datetime.now(timezone.utc),
        )

        # 3. Create articles
        article1 = repo.save_article(
            newsletter_id=newsletter.id,
            title="GPT-5 Released",
            topics=["AI & Machine Learning"],
        )

        article2 = repo.save_article(
            newsletter_id=newsletter.id,
            title="Python Best Practices",
            topics=["Software Development / Programming"],
        )

        article3 = repo.save_article(
            newsletter_id=newsletter.id,
            title="Blockchain News",
            topics=["Blockchain / Web3"],
        )

        # 4. Score articles
        score1 = scorer.calculate_score(article1, profile)
        score2 = scorer.calculate_score(article2, profile)
        score3 = scorer.calculate_score(article3, profile)

        # 5. Update scores in database
        repo.update_article_score(article1.id, score1)
        repo.update_article_score(article2.id, score2)
        repo.update_article_score(article3.id, score3)

        # 6. Verify scores
        assert score1 == 50.0  # HIGH match
        assert score2 == 30.0  # MEDIUM match
        assert score3 == 0.0  # No match

        # 7. Get high-scoring articles
        high_scoring = repo.get_articles_above_threshold(threshold=40.0)
        assert len(high_scoring) == 1
        assert high_scoring[0].title == "GPT-5 Released"

    def test_score_articles_without_scores(self, repo, scorer):
        """Test scoring only articles that don't have scores yet."""
        # Create profile
        profile = repo.create_user_profile(
            interests={
                "high": ["AI & Machine Learning"],
                "medium": [],
                "low": [],
            }
        )

        # Create newsletter
        newsletter = repo.save_newsletter(
            message_id="msg_002",
            sender="test@example.com",
            subject="Test",
            received_date=datetime.now(timezone.utc),
        )

        # Create articles - some scored, some not
        article1 = repo.save_article(
            newsletter_id=newsletter.id,
            title="Scored Article",
            topics=["AI & Machine Learning"],
            relevance_score=50.0,  # Already scored
        )

        article2 = repo.save_article(
            newsletter_id=newsletter.id,
            title="Unscored Article",
            topics=["AI & Machine Learning"],
            relevance_score=None,  # Not scored
        )

        # Get unscored articles
        unscored = repo.get_articles_without_scores()
        assert len(unscored) == 1
        assert unscored[0].id == article2.id

        # Score the unscored article
        score = scorer.calculate_score(unscored[0], profile)
        repo.update_article_score(unscored[0].id, score)

        # Verify no more unscored articles
        unscored_after = repo.get_articles_without_scores()
        assert len(unscored_after) == 0

    def test_bulk_scoring_with_score_multiple(self, repo, scorer):
        """Test batch scoring with score_multiple_articles."""
        # Create profile
        profile = repo.create_user_profile(
            interests={
                "high": ["AI & Machine Learning"],
                "medium": ["Software Development / Programming"],
                "low": [],
            }
        )

        # Create newsletter
        newsletter = repo.save_newsletter(
            message_id="msg_003",
            sender="test@example.com",
            subject="Test",
            received_date=datetime.now(timezone.utc),
        )

        # Create multiple articles
        articles = [
            repo.save_article(
                newsletter_id=newsletter.id,
                title=f"Article {i}",
                topics=["AI & Machine Learning"],
            )
            for i in range(5)
        ]

        # Batch score all articles
        scores = scorer.score_multiple_articles(articles, profile)

        # Update all scores in database
        for article_id, score in scores.items():
            repo.update_article_score(article_id, score)

        # Verify all articles have scores
        unscored = repo.get_articles_without_scores()
        assert len(unscored) == 0

        # Verify all scores are correct
        all_articles = repo.get_articles_by_newsletter(newsletter.id)
        for article in all_articles:
            assert article.relevance_score == 50.0

    def test_score_update_validation(self, repo, scorer):
        """Test that score updates validate ranges."""
        # Create profile and article
        profile = repo.create_user_profile(
            interests={"high": ["AI & Machine Learning"], "medium": [], "low": []}
        )

        newsletter = repo.save_newsletter(
            message_id="msg_004",
            sender="test@example.com",
            subject="Test",
            received_date=datetime.now(timezone.utc),
        )

        article = repo.save_article(
            newsletter_id=newsletter.id,
            title="Test Article",
            topics=["AI & Machine Learning"],
        )

        # Test valid score
        repo.update_article_score(article.id, 75.0)
        updated = repo.session.get(Article, article.id)
        assert updated.relevance_score == 75.0

        # Test invalid scores
        with pytest.raises(ValueError, match="must be 0-100"):
            repo.update_article_score(article.id, -10.0)

        with pytest.raises(ValueError, match="must be 0-100"):
            repo.update_article_score(article.id, 150.0)

    def test_get_articles_above_threshold(self, repo, scorer):
        """Test filtering articles by relevance threshold."""
        # Create profile
        profile = repo.create_user_profile(
            interests={
                "high": ["AI & Machine Learning"],
                "medium": ["Software Development / Programming"],
                "low": ["Cloud & DevOps (AWS, Azure, GCP)"],
            }
        )

        # Create newsletter
        newsletter = repo.save_newsletter(
            message_id="msg_005",
            sender="test@example.com",
            subject="Test",
            received_date=datetime.now(timezone.utc),
        )

        # Create articles with different scores
        articles_data = [
            ("High Score", ["AI & Machine Learning"], 50.0),
            (
                "Medium Score",
                ["Software Development / Programming"],
                30.0,
            ),
            ("Low Score", ["Cloud & DevOps (AWS, Azure, GCP)"], 15.0),
            ("No Score", ["Blockchain / Web3"], 0.0),
        ]

        for title, topics, expected_score in articles_data:
            article = repo.save_article(
                newsletter_id=newsletter.id,
                title=title,
                topics=topics,
            )
            score = scorer.calculate_score(article, profile)
            assert score == expected_score
            repo.update_article_score(article.id, score)

        # Test different thresholds
        above_40 = repo.get_articles_above_threshold(threshold=40.0)
        assert len(above_40) == 1
        assert above_40[0].title == "High Score"

        above_20 = repo.get_articles_above_threshold(threshold=20.0)
        assert len(above_20) == 2
        assert above_20[0].title == "High Score"
        assert above_20[1].title == "Medium Score"

        above_10 = repo.get_articles_above_threshold(threshold=10.0)
        assert len(above_10) == 3

        above_0 = repo.get_articles_above_threshold(threshold=0.0)
        assert len(above_0) == 4  # All articles including 0.0 score (>=)

    def test_rescoring_after_interest_update(self, repo, scorer):
        """Test that articles can be rescored when interests change."""
        # Create initial profile
        profile = repo.create_user_profile(
            interests={
                "high": [],
                "medium": ["AI & Machine Learning"],
                "low": [],
            }
        )

        # Create newsletter and article
        newsletter = repo.save_newsletter(
            message_id="msg_006",
            sender="test@example.com",
            subject="Test",
            received_date=datetime.now(timezone.utc),
        )

        article = repo.save_article(
            newsletter_id=newsletter.id,
            title="AI News",
            topics=["AI & Machine Learning"],
        )

        # Initial score (MEDIUM match)
        score1 = scorer.calculate_score(article, profile)
        assert score1 == 30.0
        repo.update_article_score(article.id, score1)

        # Update interests - move AI to HIGH tier
        repo.update_user_interests(
            user_id="default_user",
            interests={
                "high": ["AI & Machine Learning"],
                "medium": [],
                "low": [],
            },
        )

        # Rescore with updated profile
        updated_profile = repo.get_user_profile()
        score2 = scorer.calculate_score(article, updated_profile)
        assert score2 == 50.0
        repo.update_article_score(article.id, score2)

        # Verify score was updated
        refreshed_article = repo.session.get(Article, article.id)
        assert refreshed_article.relevance_score == 50.0

    def test_explain_score_integration(self, repo, scorer):
        """Test score explanation with database objects."""
        # Create profile
        profile = repo.create_user_profile(
            interests={
                "high": ["AI & Machine Learning"],
                "medium": ["Software Development / Programming"],
                "low": [],
            }
        )

        # Create newsletter and article
        newsletter = repo.save_newsletter(
            message_id="msg_007",
            sender="test@example.com",
            subject="Test",
            received_date=datetime.now(timezone.utc),
        )

        article = repo.save_article(
            newsletter_id=newsletter.id,
            title="AI Development Tutorial",
            topics=["AI & Machine Learning", "Software Development / Programming"],
        )

        # Get explanation
        explanation = scorer.explain_score(article, profile)

        # Verify explanation format
        assert "80/100" in explanation
        assert "AI & Machine Learning (HIGH): +50" in explanation
        assert "Software Development / Programming (MEDIUM): +30" in explanation


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
