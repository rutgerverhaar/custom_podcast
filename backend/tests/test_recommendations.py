"""Tests for the recommendations module.

Tests cover:
- Article display formatting
- Rating input handling
- Session summary generation
- Unrated article filtering
- Full recommendation flow
"""

import pytest
from unittest.mock import patch, MagicMock
from datetime import datetime, timezone
from io import StringIO

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.storage.models import Base, Article, UserProfile, ArticleFeedback
from src.storage.repository import NewsletterRepository
from src.personalization.recommendations import (
    display_article,
    get_rating_input,
    print_session_summary,
    run_recommendations,
    get_unrated_articles,
    check_recommendations_available,
    QUIT_SIGNAL,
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
def sample_article(db_session):
    """Create sample article for testing."""
    # First create a newsletter (required for FK)
    from src.storage.models import Newsletter
    
    newsletter = Newsletter(
        message_id="test-msg-001",
        sender="test@example.com",
        subject="Test Newsletter",
        received_date=datetime.now(timezone.utc),
    )
    db_session.add(newsletter)
    db_session.commit()
    
    article = Article(
        newsletter_id=newsletter.id,
        title="Test Article: AI Revolution in 2025",
        summary="A comprehensive look at how AI is changing the world.",
        url="https://example.com/ai-revolution",
        topics=["AI & Machine Learning", "Software Development / Programming"],
        relevance_score=75.0,
    )
    db_session.add(article)
    db_session.commit()
    return article


@pytest.fixture
def onboarded_profile(repo):
    """Create onboarded user profile."""
    return repo.create_user_profile(
        user_id="default_user",
        interests={
            "high": ["AI & Machine Learning"],
            "medium": ["Software Development / Programming"],
            "low": ["Cloud & DevOps (AWS, Azure, GCP)"],
        },
        onboarding_completed=True,
    )


# Unit Tests


class TestDisplayArticle:
    """Tests for display_article function."""

    def test_display_full_article(self, sample_article, capsys):
        """Test displaying article with all fields."""
        display_article(sample_article, 1, 5)
        
        captured = capsys.readouterr()
        assert "Article 1 of 5" in captured.out
        assert sample_article.title in captured.out
        assert sample_article.summary in captured.out
        assert sample_article.url in captured.out
        assert "AI & Machine Learning" in captured.out
        assert "75/100" in captured.out

    def test_display_minimal_article(self, db_session, capsys):
        """Test displaying article with minimal fields."""
        from src.storage.models import Newsletter
        
        newsletter = Newsletter(
            message_id="test-msg-002",
            sender="test@example.com",
            subject="Test",
            received_date=datetime.now(timezone.utc),
        )
        db_session.add(newsletter)
        db_session.commit()
        
        article = Article(
            newsletter_id=newsletter.id,
            title="Minimal Article",
            topics=["Python"],
        )
        db_session.add(article)
        db_session.commit()
        
        display_article(article, 3, 10)
        
        captured = capsys.readouterr()
        assert "Article 3 of 10" in captured.out
        assert "Minimal Article" in captured.out
        assert "Python" in captured.out


class TestGetRatingInput:
    """Tests for get_rating_input function."""

    def test_valid_rating_1(self):
        """Test valid rating of 1."""
        with patch("builtins.input", return_value="1"):
            rating = get_rating_input()
        assert rating == 1

    def test_valid_rating_5(self):
        """Test valid rating of 5."""
        with patch("builtins.input", return_value="5"):
            rating = get_rating_input()
        assert rating == 5

    def test_skip_with_s(self):
        """Test skip with 's' input."""
        with patch("builtins.input", return_value="s"):
            rating = get_rating_input()
        assert rating is None

    def test_skip_with_empty(self):
        """Test skip with empty input."""
        with patch("builtins.input", return_value=""):
            rating = get_rating_input()
        assert rating is None

    def test_quit_with_q(self):
        """Test quit with 'q' input."""
        with patch("builtins.input", return_value="q"):
            rating = get_rating_input()
        assert rating == QUIT_SIGNAL

    def test_invalid_then_valid(self):
        """Test invalid input followed by valid."""
        with patch("builtins.input", side_effect=["invalid", "abc", "3"]):
            rating = get_rating_input()
        assert rating == 3

    def test_out_of_range_then_valid(self):
        """Test out of range input followed by valid."""
        with patch("builtins.input", side_effect=["0", "6", "4"]):
            rating = get_rating_input()
        assert rating == 4

    def test_eof_error_returns_quit(self):
        """Test EOFError returns quit signal."""
        with patch("builtins.input", side_effect=EOFError):
            rating = get_rating_input()
        assert rating == QUIT_SIGNAL


class TestPrintSessionSummary:
    """Tests for print_session_summary function."""

    def test_summary_with_ratings(self, capsys):
        """Test summary with ratings."""
        print_session_summary(
            total_shown=5,
            ratings=[5, 4, 3, 5, 4],
            skipped=0,
        )
        
        captured = capsys.readouterr()
        assert "Articles reviewed: 5" in captured.out
        assert "Articles rated:    5" in captured.out
        assert "Average rating:    4.2 stars" in captured.out
        assert "5 stars:" in captured.out

    def test_summary_with_skips(self, capsys):
        """Test summary with skipped articles."""
        print_session_summary(
            total_shown=5,
            ratings=[4, 5],
            skipped=3,
        )
        
        captured = capsys.readouterr()
        assert "Articles reviewed: 5" in captured.out
        assert "Articles rated:    2" in captured.out
        assert "Articles skipped:  3" in captured.out

    def test_summary_all_skipped(self, capsys):
        """Test summary when all articles skipped."""
        print_session_summary(
            total_shown=3,
            ratings=[],
            skipped=3,
        )
        
        captured = capsys.readouterr()
        assert "Articles reviewed: 3" in captured.out
        assert "Articles skipped:  3" in captured.out

    def test_summary_great_match(self, capsys):
        """Test great match message for high ratings."""
        print_session_summary(
            total_shown=5,
            ratings=[5, 5, 4, 5, 4],
            skipped=0,
        )
        
        captured = capsys.readouterr()
        assert "Great match!" in captured.out

    def test_summary_low_ratings_message(self, capsys):
        """Test low ratings message."""
        print_session_summary(
            total_shown=5,
            ratings=[1, 2, 1, 2, 1],
            skipped=0,
        )
        
        captured = capsys.readouterr()
        assert "Many low ratings" in captured.out


class TestGetUnratedArticles:
    """Tests for get_unrated_articles function."""

    def test_returns_unrated(self, repo, sample_article, onboarded_profile):
        """Test returns articles not yet rated."""
        articles = get_unrated_articles(repo, threshold=50.0, limit=10, user_id="default_user")
        
        assert len(articles) == 1
        assert articles[0].id == sample_article.id

    def test_excludes_rated(self, repo, sample_article, onboarded_profile):
        """Test excludes already rated articles."""
        # Rate the article
        repo.save_feedback(article_id=sample_article.id, rating=4, user_id="default_user")
        
        articles = get_unrated_articles(repo, threshold=50.0, limit=10, user_id="default_user")
        
        assert len(articles) == 0

    def test_respects_threshold(self, repo, db_session, onboarded_profile):
        """Test respects relevance threshold."""
        from src.storage.models import Newsletter
        
        newsletter = Newsletter(
            message_id="test-msg-003",
            sender="test@example.com",
            subject="Test",
            received_date=datetime.now(timezone.utc),
        )
        db_session.add(newsletter)
        db_session.commit()
        
        # Low relevance article
        low_article = Article(
            newsletter_id=newsletter.id,
            title="Low Relevance Article",
            topics=["Other"],
            relevance_score=30.0,
        )
        db_session.add(low_article)
        db_session.commit()
        
        articles = get_unrated_articles(repo, threshold=50.0, limit=10, user_id="default_user")
        
        assert len(articles) == 0

    def test_respects_limit(self, repo, db_session, onboarded_profile):
        """Test respects article limit."""
        from src.storage.models import Newsletter
        
        newsletter = Newsletter(
            message_id="test-msg-004",
            sender="test@example.com",
            subject="Test",
            received_date=datetime.now(timezone.utc),
        )
        db_session.add(newsletter)
        db_session.commit()
        
        # Create multiple high-relevance articles
        for i in range(5):
            article = Article(
                newsletter_id=newsletter.id,
                title=f"Article {i}",
                topics=["AI & Machine Learning"],
                relevance_score=80.0,
            )
            db_session.add(article)
        db_session.commit()
        
        articles = get_unrated_articles(repo, threshold=50.0, limit=3, user_id="default_user")
        
        assert len(articles) == 3


class TestCheckRecommendationsAvailable:
    """Tests for check_recommendations_available function."""

    def test_no_profile(self, repo):
        """Test response when no profile exists."""
        result = check_recommendations_available(repo)
        
        assert result["available"] is False
        assert result["profile_exists"] is False
        assert "onboarding" in result["message"].lower()

    def test_not_onboarded(self, repo):
        """Test response when onboarding not complete."""
        repo.create_user_profile(
            interests={"high": [], "medium": [], "low": []},
            onboarding_completed=False,
        )
        
        result = check_recommendations_available(repo)
        
        assert result["available"] is False
        assert result["profile_exists"] is True
        assert result["onboarding_completed"] is False

    def test_no_articles(self, repo, onboarded_profile):
        """Test response when no articles above threshold."""
        result = check_recommendations_available(repo, threshold=50.0)
        
        assert result["available"] is False
        assert result["count"] == 0

    def test_articles_available(self, repo, sample_article, onboarded_profile):
        """Test response when articles are available."""
        result = check_recommendations_available(repo, threshold=50.0)
        
        assert result["available"] is True
        assert result["count"] == 1


class TestRunRecommendations:
    """Tests for run_recommendations function."""

    def test_no_profile(self, repo, capsys):
        """Test handles missing profile."""
        result = run_recommendations(repo)
        
        assert result is False
        captured = capsys.readouterr()
        assert "No user profile" in captured.out

    def test_not_onboarded(self, repo, capsys):
        """Test handles incomplete onboarding."""
        repo.create_user_profile(
            interests={"high": [], "medium": [], "low": []},
            onboarding_completed=False,
        )
        
        result = run_recommendations(repo)
        
        assert result is False
        captured = capsys.readouterr()
        assert "Onboarding not completed" in captured.out

    def test_no_articles(self, repo, onboarded_profile, capsys):
        """Test handles no available articles."""
        result = run_recommendations(repo, threshold=50.0)
        
        assert result is True
        captured = capsys.readouterr()
        assert "No new recommendations" in captured.out

    def test_rate_single_article(self, repo, sample_article, onboarded_profile, capsys):
        """Test rating a single article."""
        with patch("builtins.input", return_value="4"):
            result = run_recommendations(repo, threshold=50.0)
        
        assert result is True
        
        # Verify feedback was saved
        feedback = repo.get_feedback_by_user("default_user")
        assert len(feedback) == 1
        assert feedback[0].rating == 4
        assert feedback[0].article_id == sample_article.id

    def test_skip_article(self, repo, sample_article, onboarded_profile, capsys):
        """Test skipping an article."""
        with patch("builtins.input", return_value="s"):
            result = run_recommendations(repo, threshold=50.0)
        
        assert result is True
        
        # Verify skip was recorded
        feedback = repo.get_feedback_by_user("default_user")
        assert len(feedback) == 1
        assert feedback[0].rating is None

    def test_quit_early(self, repo, sample_article, onboarded_profile, capsys):
        """Test quitting session early."""
        with patch("builtins.input", return_value="q"):
            result = run_recommendations(repo, threshold=50.0)
        
        assert result is True
        captured = capsys.readouterr()
        assert "Session ended early" in captured.out

    def test_keyboard_interrupt(self, repo, sample_article, onboarded_profile, capsys):
        """Test handling KeyboardInterrupt."""
        with patch("builtins.input", side_effect=KeyboardInterrupt):
            result = run_recommendations(repo, threshold=50.0)
        
        assert result is False
        captured = capsys.readouterr()
        assert "Session cancelled" in captured.out
