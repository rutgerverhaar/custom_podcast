"""Unit tests for Phase 8A: Personalization database models and repository.

Tests user profiles, articles, and feedback storage.
"""

from datetime import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.storage.models import Base, Newsletter, UserProfile, Article, ArticleFeedback
from src.storage.repository import NewsletterRepository


def setup_test_db():
    """Create in-memory test database."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    return Session(), engine


def test_user_profile_creation():
    """Test creating a user profile with interests."""
    session, engine = setup_test_db()
    repo = NewsletterRepository(session)

    # Create profile
    interests = {
        "high": ["AI & Machine Learning", "Python"],
        "medium": ["Cloud & DevOps"],
        "low": ["Blockchain"]
    }
    profile = repo.create_user_profile(interests=interests)

    assert profile is not None
    assert profile.user_id == "default_user"
    assert profile.interests == interests
    assert profile.onboarding_completed is False
    print("[PASS] User profile creation works")

    session.close()
    engine.dispose()


def test_user_profile_duplicate_prevention():
    """Test that creating duplicate profiles returns existing one."""
    session, engine = setup_test_db()
    repo = NewsletterRepository(session)

    # Create first profile
    profile1 = repo.create_user_profile()
    
    # Try to create duplicate
    profile2 = repo.create_user_profile()

    assert profile1.id == profile2.id
    assert session.query(UserProfile).count() == 1
    print("[PASS] Duplicate user profiles prevented")

    session.close()
    engine.dispose()


def test_user_profile_update():
    """Test updating user interests."""
    session, engine = setup_test_db()
    repo = NewsletterRepository(session)

    # Create and update profile
    profile = repo.create_user_profile()
    
    new_interests = {
        "high": ["AI & Machine Learning"],
        "medium": ["Software Development"],
        "low": []
    }
    repo.update_user_interests("default_user", new_interests)

    # Verify update
    updated = repo.get_user_profile()
    assert updated.interests == new_interests
    assert updated.onboarding_completed is True
    print("[PASS] User profile update works")

    session.close()
    engine.dispose()


def test_user_profile_deletion():
    """Test deleting user profile and cascade to feedback."""
    session, engine = setup_test_db()
    repo = NewsletterRepository(session)

    # Create profile
    repo.create_user_profile()
    
    # Create newsletter and article for feedback test
    newsletter = Newsletter(
        message_id="test_msg",
        sender="test@test.com",
        subject="Test",
        received_date=datetime.now()
    )
    session.add(newsletter)
    session.commit()
    
    article = repo.save_article(
        newsletter_id=newsletter.id,
        title="Test Article",
        topics=["AI"]
    )
    
    # Add feedback
    repo.save_feedback(article_id=article.id, rating=5)

    # Delete profile
    deleted = repo.delete_user_profile()
    
    assert deleted is True
    assert repo.get_user_profile() is None
    assert session.query(ArticleFeedback).count() == 0
    print("[PASS] User profile deletion with feedback cascade works")

    session.close()
    engine.dispose()


def test_article_creation():
    """Test creating articles linked to newsletters."""
    session, engine = setup_test_db()
    repo = NewsletterRepository(session)

    # Create newsletter first
    newsletter = Newsletter(
        message_id="test_msg",
        sender="newsletter@test.com",
        subject="Tech Weekly",
        received_date=datetime.now()
    )
    session.add(newsletter)
    session.commit()

    # Create article
    article = repo.save_article(
        newsletter_id=newsletter.id,
        title="GPT-5 Released",
        summary="OpenAI announces GPT-5",
        url="https://example.com/article",
        topics=["AI & Machine Learning", "LLM"],
        relevance_score=87.5
    )

    assert article.id is not None
    assert article.newsletter_id == newsletter.id
    assert article.title == "GPT-5 Released"
    assert article.topics == ["AI & Machine Learning", "LLM"]
    assert article.relevance_score == 87.5
    print("[PASS] Article creation works")

    session.close()
    engine.dispose()


def test_article_retrieval_by_newsletter():
    """Test getting all articles from a newsletter."""
    session, engine = setup_test_db()
    repo = NewsletterRepository(session)

    # Create newsletter
    newsletter = Newsletter(
        message_id="test_msg",
        sender="newsletter@test.com",
        subject="Tech Weekly",
        received_date=datetime.now()
    )
    session.add(newsletter)
    session.commit()

    # Create multiple articles
    repo.save_article(newsletter.id, "Article 1", ["AI"])
    repo.save_article(newsletter.id, "Article 2", ["Cloud"])
    repo.save_article(newsletter.id, "Article 3", ["Security"])

    articles = repo.get_articles_by_newsletter(newsletter.id)
    assert len(articles) == 3
    print("[PASS] Article retrieval by newsletter works")

    session.close()
    engine.dispose()


def test_article_scoring_update():
    """Test updating article relevance scores."""
    session, engine = setup_test_db()
    repo = NewsletterRepository(session)

    # Create newsletter and article
    newsletter = Newsletter(
        message_id="test_msg",
        sender="test@test.com",
        subject="Test",
        received_date=datetime.now()
    )
    session.add(newsletter)
    session.commit()

    article = repo.save_article(newsletter.id, "Test", ["AI"])
    assert article.relevance_score is None

    # Update score
    repo.update_article_score(article.id, 92.3)

    # Verify
    updated = session.get(Article, article.id)
    assert updated.relevance_score == 92.3
    print("[PASS] Article score update works")

    session.close()
    engine.dispose()


def test_article_filtering_by_threshold():
    """Test getting articles above relevance threshold."""
    session, engine = setup_test_db()
    repo = NewsletterRepository(session)

    # Create newsletter
    newsletter = Newsletter(
        message_id="test_msg",
        sender="test@test.com",
        subject="Test",
        received_date=datetime.now()
    )
    session.add(newsletter)
    session.commit()

    # Create articles with different scores
    repo.save_article(newsletter.id, "High", ["AI"], relevance_score=95.0)
    repo.save_article(newsletter.id, "Medium", ["Cloud"], relevance_score=60.0)
    repo.save_article(newsletter.id, "Low", ["Security"], relevance_score=30.0)

    # Filter by threshold
    high_articles = repo.get_articles_above_threshold(70.0)
    assert len(high_articles) == 1
    assert high_articles[0].title == "High"

    medium_articles = repo.get_articles_above_threshold(50.0)
    assert len(medium_articles) == 2
    print("[PASS] Article filtering by threshold works")

    session.close()
    engine.dispose()


def test_feedback_creation():
    """Test recording user feedback."""
    session, engine = setup_test_db()
    repo = NewsletterRepository(session)

    # Create newsletter and article
    newsletter = Newsletter(
        message_id="test_msg",
        sender="test@test.com",
        subject="Test",
        received_date=datetime.now()
    )
    session.add(newsletter)
    session.commit()

    article = repo.save_article(newsletter.id, "Test Article", ["AI"])

    # Save feedback
    feedback = repo.save_feedback(article_id=article.id, rating=5)

    assert feedback.id is not None
    assert feedback.article_id == article.id
    assert feedback.rating == 5
    assert feedback.user_id == "default_user"
    print("[PASS] Feedback creation works")

    session.close()
    engine.dispose()


def test_feedback_skip_recording():
    """Test recording skipped articles (rating = None)."""
    session, engine = setup_test_db()
    repo = NewsletterRepository(session)

    # Create newsletter and article
    newsletter = Newsletter(
        message_id="test_msg",
        sender="test@test.com",
        subject="Test",
        received_date=datetime.now()
    )
    session.add(newsletter)
    session.commit()

    article = repo.save_article(newsletter.id, "Test Article", ["AI"])

    # Skip article
    feedback = repo.save_feedback(article_id=article.id, rating=None)

    assert feedback.rating is None
    print("[PASS] Skip feedback recording works")

    session.close()
    engine.dispose()


def test_feedback_retrieval_by_user():
    """Test getting all feedback from a user."""
    session, engine = setup_test_db()
    repo = NewsletterRepository(session)

    # Create newsletter and articles
    newsletter = Newsletter(
        message_id="test_msg",
        sender="test@test.com",
        subject="Test",
        received_date=datetime.now()
    )
    session.add(newsletter)
    session.commit()

    article1 = repo.save_article(newsletter.id, "Article 1", ["AI"])
    article2 = repo.save_article(newsletter.id, "Article 2", ["Cloud"])
    article3 = repo.save_article(newsletter.id, "Article 3", ["Security"])

    # Add feedback
    repo.save_feedback(article1.id, 5)
    repo.save_feedback(article2.id, 3)
    repo.save_feedback(article3.id, None)  # Skipped

    # Retrieve feedback
    feedback_list = repo.get_feedback_by_user(limit=10)
    assert len(feedback_list) == 3
    
    # Check all articles are present (order may vary due to identical timestamps)
    article_ids = {f.article_id for f in feedback_list}
    assert article_ids == {article1.id, article2.id, article3.id}
    print("[PASS] Feedback retrieval by user works")

    session.close()
    engine.dispose()


def test_json_storage_in_interests():
    """Test that JSON is properly stored and retrieved."""
    session, engine = setup_test_db()
    repo = NewsletterRepository(session)

    # Create profile with complex interests
    interests = {
        "high": ["AI & Machine Learning", "Software Development / Programming"],
        "medium": ["Cloud & DevOps (AWS, Azure, GCP)", "Data Science & Analytics"],
        "low": ["Blockchain / Web3", "Hardware / IoT"]
    }
    profile = repo.create_user_profile(interests=interests)

    # Retrieve and verify JSON
    retrieved = repo.get_user_profile()
    assert retrieved.interests == interests
    assert len(retrieved.interests["high"]) == 2
    assert len(retrieved.interests["medium"]) == 2
    assert len(retrieved.interests["low"]) == 2
    print("[PASS] JSON storage in interests works")

    session.close()
    engine.dispose()


def test_json_storage_in_topics():
    """Test that article topics are properly stored as JSON."""
    session, engine = setup_test_db()
    repo = NewsletterRepository(session)

    # Create newsletter and article
    newsletter = Newsletter(
        message_id="test_msg",
        sender="test@test.com",
        subject="Test",
        received_date=datetime.now()
    )
    session.add(newsletter)
    session.commit()

    topics = ["AI & Machine Learning", "Cloud & DevOps", "Python"]
    article = repo.save_article(newsletter.id, "Test", topics)

    # Retrieve and verify
    retrieved = session.get(Article, article.id)
    assert retrieved.topics == topics
    assert len(retrieved.topics) == 3
    print("[PASS] JSON storage in topics works")

    session.close()
    engine.dispose()


def run_all_tests():
    """Run all Phase 8A tests."""
    print("\n" + "="*60)
    print("Phase 8A: Personalization Models & Repository Tests")
    print("="*60 + "\n")

    tests = [
        test_user_profile_creation,
        test_user_profile_duplicate_prevention,
        test_user_profile_update,
        test_user_profile_deletion,
        test_article_creation,
        test_article_retrieval_by_newsletter,
        test_article_scoring_update,
        test_article_filtering_by_threshold,
        test_feedback_creation,
        test_feedback_skip_recording,
        test_feedback_retrieval_by_user,
        test_json_storage_in_interests,
        test_json_storage_in_topics,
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

    print("\n" + "="*60)
    print(f"Results: {passed} passed, {failed} failed")
    print("="*60)

    if failed == 0:
        print("\n[SUCCESS] All Phase 8A tests passed!")
        return 0
    else:
        print(f"\n[ERROR] {failed} test(s) failed")
        return 1


if __name__ == "__main__":
    import sys
    sys.exit(run_all_tests())
