"""Data access layer for newsletter storage."""

from datetime import datetime, timezone
from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from loguru import logger

from .models import Newsletter, MonitorState, UserProfile, Article, ArticleFeedback


class NewsletterRepository:
    """Repository for newsletter data operations.

    Session Lifecycle:
        The caller is responsible for managing the session lifecycle.
        Always close the session when done to prevent connection leaks.

        Example:
            >>> from sqlalchemy.orm import sessionmaker
            >>> Session = sessionmaker(bind=engine)
            >>> session = Session()
            >>> try:
            ...     repo = NewsletterRepository(session)
            ...     repo.save_newsletter(...)
            ...     session.commit()
            ... except Exception:
            ...     session.rollback()
            ...     raise
            ... finally:
            ...     session.close()
    """

    def __init__(self, session: Session):
        """Initialize repository with database session.

        Args:
            session: SQLAlchemy session (caller must manage lifecycle)
        """
        self.session = session

    def save_newsletter(
        self,
        message_id: str,
        sender: str,
        subject: str,
        received_date: datetime,
        body_preview: Optional[str] = None,
        classification_confidence: Optional[str] = None,
        classification_reason: Optional[str] = None,
    ) -> Optional[Newsletter]:
        """Save a newsletter to the database.

        Args:
            message_id: Unique email message ID
            sender: Email sender address
            subject: Email subject
            received_date: Date email was received
            body_preview: Email body preview text
            classification_confidence: Agent confidence level (HIGH/MEDIUM/LOW)
            classification_reason: Agent reasoning

        Returns:
            Newsletter object if saved, None if duplicate

        Example:
            >>> newsletter = repo.save_newsletter(
            ...     message_id="msg123",
            ...     sender="news@techcrunch.com",
            ...     subject="This Week in AI",
            ...     received_date=datetime.now()
            ... )
        """
        newsletter = Newsletter(
            message_id=message_id,
            sender=sender,
            subject=subject,
            received_date=received_date,
            body_preview=body_preview,
            classification_confidence=classification_confidence,
            classification_reason=classification_reason,
        )

        try:
            self.session.add(newsletter)
            self.session.commit()
            logger.info(f"Saved newsletter: {subject[:50]}... from {sender}")
            return newsletter
        except IntegrityError:
            self.session.rollback()
            logger.warning(f"Duplicate newsletter skipped: {message_id}")
            return None

    def get_last_check_timestamp(self) -> Optional[datetime]:
        """Get the timestamp of the last inbox check.

        Returns:
            Last check timestamp or None if never checked

        Example:
            >>> last_check = repo.get_last_check_timestamp()
            >>> if last_check:
            ...     print(f"Last checked: {last_check}")
        """
        state = self.session.query(MonitorState).order_by(MonitorState.id.desc()).first()
        return state.last_check_timestamp if state else None

    def update_last_check_timestamp(self, timestamp: datetime) -> None:
        """Update the last check timestamp.

        Args:
            timestamp: New timestamp to store (timezone-aware timestamps
                      will be converted to naive UTC for consistent storage)

        Example:
            >>> from datetime import datetime
            >>> repo.update_last_check_timestamp(datetime.utcnow())
        """
        # Normalize to naive UTC for consistent storage
        # This prevents "can't compare offset-naive and offset-aware" errors
        if timestamp.tzinfo is not None:
            timestamp = timestamp.astimezone(timezone.utc).replace(tzinfo=None)

        state = MonitorState(last_check_timestamp=timestamp)
        self.session.add(state)
        self.session.commit()
        logger.info(f"Updated last check timestamp to {timestamp}")

    def get_all_newsletters(self, limit: int = 100) -> list[Newsletter]:
        """Retrieve newsletters from database.

        Args:
            limit: Maximum number of newsletters to return

        Returns:
            List of Newsletter objects ordered by received_date DESC

        Example:
            >>> newsletters = repo.get_all_newsletters(limit=10)
            >>> for nl in newsletters:
            ...     print(nl.subject)
        """
        return (
            self.session.query(Newsletter)
            .order_by(Newsletter.received_date.desc())
            .limit(limit)
            .all()
        )

    def get_newsletters_by_sender(self, sender: str) -> list[Newsletter]:
        """Get newsletters from a specific sender.

        Args:
            sender: Email address to filter by (case-insensitive partial match)

        Returns:
            List of Newsletter objects

        Example:
            >>> newsletters = repo.get_newsletters_by_sender("techcrunch.com")
        """
        return (
            self.session.query(Newsletter)
            .filter(Newsletter.sender.ilike(f"%{sender}%"))
            .order_by(Newsletter.received_date.desc())
            .all()
        )

    def count_newsletters(self) -> int:
        """Count total newsletters in database.

        Returns:
            Total number of newsletters

        Example:
            >>> total = repo.count_newsletters()
            >>> print(f"Total newsletters: {total}")
        """
        return self.session.query(Newsletter).count()

    # User Profile methods (Phase 8A)

    def create_user_profile(
        self,
        user_id: str = "default_user",
        interests: Optional[dict] = None,
        onboarding_completed: bool = False,
    ) -> UserProfile:
        """Create or get user profile.

        Args:
            user_id: User identifier (default: "default_user")
            interests: User interests {"high": [...], "medium": [...], "low": [...]}
            onboarding_completed: Whether onboarding is complete (default: False)

        Returns:
            UserProfile object

        Example:
            >>> profile = repo.create_user_profile(
            ...     interests={"high": ["AI"], "medium": ["Cloud"], "low": []},
            ...     onboarding_completed=True
            ... )
        """
        if interests is None:
            interests = {"high": [], "medium": [], "low": []}

        # Check if profile already exists
        existing = self.get_user_profile(user_id)
        if existing:
            logger.info(f"User profile already exists for {user_id}")
            return existing

        profile = UserProfile(
            user_id=user_id,
            interests=interests,
            onboarding_completed=onboarding_completed,
        )

        try:
            self.session.add(profile)
            self.session.commit()
            logger.info(f"Created user profile for {user_id}")
            return profile
        except IntegrityError:
            self.session.rollback()
            # Race condition: profile was created between check and insert
            existing = self.get_user_profile(user_id)
            if existing:
                return existing
            raise

    def get_user_profile(self, user_id: str = "default_user") -> Optional[UserProfile]:
        """Retrieve user profile.

        Args:
            user_id: User identifier

        Returns:
            UserProfile object or None if not found

        Example:
            >>> profile = repo.get_user_profile()
            >>> if profile:
            ...     print(profile.interests)
        """
        return self.session.query(UserProfile).filter(UserProfile.user_id == user_id).first()

    def update_user_interests(
        self,
        user_id: str,
        interests: dict,
        onboarding_completed: bool = True,
    ) -> None:
        """Update user preference tiers.

        Args:
            user_id: User identifier
            interests: Updated interests dict with structure:
                {
                    "high": ["topic1", "topic2"],    # High priority topics
                    "medium": ["topic3"],             # Medium priority topics
                    "low": ["topic4", "topic5"]       # Low priority topics
                }
            onboarding_completed: Mark onboarding as complete

        Raises:
            ValueError: If user not found or interests structure invalid

        Example:
            >>> repo.update_user_interests(
            ...     "default_user",
            ...     {"high": ["AI", "Python"], "medium": [], "low": []}
            ... )
        """
        # Validate interests structure
        required_keys = {"high", "medium", "low"}
        if not isinstance(interests, dict) or set(interests.keys()) != required_keys:
            raise ValueError(f"Interests must have keys: {required_keys}, got: {set(interests.keys())}")
        
        for tier, topics in interests.items():
            if not isinstance(topics, list):
                raise ValueError(f"Tier '{tier}' must be a list, got: {type(topics)}")
            if not all(isinstance(t, str) for t in topics):
                raise ValueError(f"All topics in '{tier}' must be strings")

        profile = self.get_user_profile(user_id)
        if not profile:
            raise ValueError(f"User profile not found: {user_id}")

        profile.interests = interests
        profile.onboarding_completed = onboarding_completed
        self.session.commit()
        logger.info(f"Updated interests for {user_id}")

    def delete_user_profile(self, user_id: str = "default_user") -> bool:
        """Delete user profile and all associated feedback.

        Args:
            user_id: User identifier

        Returns:
            True if deleted, False if not found

        Example:
            >>> repo.delete_user_profile()
        """
        profile = self.get_user_profile(user_id)
        if not profile:
            return False

        # Delete associated feedback
        self.session.query(ArticleFeedback).filter(
            ArticleFeedback.user_id == user_id
        ).delete()

        # Delete profile
        self.session.delete(profile)
        self.session.commit()
        logger.info(f"Deleted user profile for {user_id}")
        return True

    # Article methods (Phase 8A)

    def save_article(
        self,
        newsletter_id: int,
        title: str,
        topics: list[str],
        summary: Optional[str] = None,
        url: Optional[str] = None,
        relevance_score: Optional[float] = None,
    ) -> Article:
        """Save extracted article.

        Args:
            newsletter_id: Parent newsletter ID
            title: Article headline
            topics: Topic tags (e.g., ["AI", "Python"])
            summary: Brief description
            url: Link to full article
            relevance_score: Computed relevance (0-100)

        Returns:
            Article object

        Example:
            >>> article = repo.save_article(
            ...     newsletter_id=1,
            ...     title="GPT-5 Released",
            ...     topics=["AI", "LLM"]
            ... )
        """
        article = Article(
            newsletter_id=newsletter_id,
            title=title,
            summary=summary,
            url=url,
            topics=topics,
            relevance_score=relevance_score,
        )

        self.session.add(article)
        self.session.commit()
        logger.info(f"Saved article: {title[:50]}...")
        return article

    def get_articles_by_newsletter(self, newsletter_id: int) -> list[Article]:
        """Get all articles from a newsletter.

        Args:
            newsletter_id: Newsletter ID

        Returns:
            List of Article objects

        Example:
            >>> articles = repo.get_articles_by_newsletter(1)
        """
        return (
            self.session.query(Article)
            .filter(Article.newsletter_id == newsletter_id)
            .all()
        )

    def get_articles_without_scores(self) -> list[Article]:
        """Get articles that haven't been scored yet.

        Returns:
            List of Article objects with relevance_score = NULL

        Example:
            >>> articles = repo.get_articles_without_scores()
        """
        return (
            self.session.query(Article)
            .filter(Article.relevance_score.is_(None))
            .all()
        )

    def update_article_score(self, article_id: int, relevance_score: float) -> None:
        """Update article relevance score.

        Args:
            article_id: Article ID
            relevance_score: Computed score (0-100)

        Raises:
            ValueError: If article not found or score out of range

        Example:
            >>> repo.update_article_score(1, 87.5)
        """
        # Validate score range
        if not (0.0 <= relevance_score <= 100.0):
            raise ValueError(f"Relevance score must be 0-100, got: {relevance_score}")

        article = self.session.get(Article, article_id)
        if not article:
            raise ValueError(f"Article not found: {article_id}")

        article.relevance_score = relevance_score
        self.session.commit()

    def get_articles_above_threshold(
        self,
        threshold: float = 50.0,
        limit: int = 100,
    ) -> list[Article]:
        """Get articles with relevance above threshold.

        Args:
            threshold: Minimum relevance score (0-100)
            limit: Maximum number to return

        Returns:
            List of Article objects ordered by relevance DESC

        Example:
            >>> articles = repo.get_articles_above_threshold(70.0, limit=10)
        """
        return (
            self.session.query(Article)
            .filter(Article.relevance_score >= threshold)
            .order_by(Article.relevance_score.desc())
            .limit(limit)
            .all()
        )

    # Feedback methods (Phase 8A)

    def save_feedback(
        self,
        article_id: int,
        rating: Optional[int],
        user_id: str = "default_user",
    ) -> ArticleFeedback:
        """Record user feedback on an article.

        Args:
            article_id: Article ID
            rating: 1-5 stars, or None for skipped
            user_id: User identifier

        Returns:
            ArticleFeedback object

        Raises:
            ValueError: If rating is not None and not in range 1-5

        Example:
            >>> feedback = repo.save_feedback(article_id=1, rating=5)
        """
        # Validate rating range
        if rating is not None and not (1 <= rating <= 5):
            raise ValueError(f"Rating must be 1-5 or None, got: {rating}")

        feedback = ArticleFeedback(
            user_id=user_id,
            article_id=article_id,
            rating=rating,
        )

        self.session.add(feedback)
        self.session.commit()
        logger.debug(f"Saved feedback for article {article_id}: {rating} stars")
        return feedback

    def get_feedback_by_user(
        self,
        user_id: str = "default_user",
        limit: Optional[int] = None,
    ) -> list[ArticleFeedback]:
        """Get all feedback from a user.

        Args:
            user_id: User identifier
            limit: Maximum number to return

        Returns:
            List of ArticleFeedback objects ordered by timestamp DESC

        Example:
            >>> feedback = repo.get_feedback_by_user(limit=20)
        """
        query = (
            self.session.query(ArticleFeedback)
            .filter(ArticleFeedback.user_id == user_id)
            .order_by(ArticleFeedback.timestamp.desc())
        )

        if limit:
            query = query.limit(limit)

        return query.all()

    def get_feedback_for_article(self, article_id: int) -> list[ArticleFeedback]:
        """Get all feedback for an article.

        Args:
            article_id: Article ID

        Returns:
            List of ArticleFeedback objects

        Example:
            >>> feedback = repo.get_feedback_for_article(1)
        """
        return (
            self.session.query(ArticleFeedback)
            .filter(ArticleFeedback.article_id == article_id)
            .all()
        )
