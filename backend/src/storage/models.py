"""SQLAlchemy data models for newsletter storage and personalization."""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, Float, Boolean, ForeignKey, JSON, create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import declarative_base
from sqlalchemy.sql import func

Base = declarative_base()


class Newsletter(Base):
    """Stores identified newsletters with metadata."""

    __tablename__ = "newsletters"

    id = Column(Integer, primary_key=True, autoincrement=True)
    message_id = Column(String(512), unique=True, nullable=False, index=True)
    sender = Column(String(256), nullable=False, index=True)
    subject = Column(Text, nullable=False)
    received_date = Column(DateTime, nullable=False, index=True)
    body_preview = Column(Text, nullable=True)
    classification_confidence = Column(String(20), nullable=True)  # HIGH/MEDIUM/LOW
    classification_reason = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)

    def __repr__(self):
        return f"<Newsletter(id={self.id}, sender='{self.sender}', subject='{self.subject[:50]}...')>"


class MonitorState(Base):
    """Tracks the last processed timestamp for incremental monitoring."""

    __tablename__ = "monitor_state"

    id = Column(Integer, primary_key=True, autoincrement=True)
    last_check_timestamp = Column(DateTime, nullable=False)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<MonitorState(last_check={self.last_check_timestamp})>"


class UserProfile(Base):
    """Stores user preferences for personalized recommendations."""

    __tablename__ = "user_profile"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(256), unique=True, nullable=False, default="default_user")
    interests = Column(JSON, nullable=False)  # {"high": [...], "medium": [...], "low": [...]}
    onboarding_completed = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<UserProfile(user_id='{self.user_id}', onboarding={self.onboarding_completed})>"


class Article(Base):
    """Stores individual articles extracted from newsletters."""

    __tablename__ = "articles"

    id = Column(Integer, primary_key=True, autoincrement=True)
    newsletter_id = Column(Integer, ForeignKey("newsletters.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(Text, nullable=False)
    summary = Column(Text, nullable=True)
    url = Column(String(2048), nullable=True)
    topics = Column(JSON, nullable=False)  # ["AI & Machine Learning", "Python"]
    relevance_score = Column(Float, nullable=True)  # 0-100
    created_at = Column(DateTime, server_default=func.now(), nullable=False)

    def __repr__(self):
        return f"<Article(id={self.id}, title='{self.title[:50]}...')>"


class ArticleFeedback(Base):
    """Stores user feedback (ratings) on articles."""

    __tablename__ = "article_feedback"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(256), nullable=False, default="default_user", index=True)
    article_id = Column(Integer, ForeignKey("articles.id", ondelete="CASCADE"), nullable=False, index=True)
    rating = Column(Integer, nullable=True)  # 1-5 stars, NULL for skipped
    timestamp = Column(DateTime, server_default=func.now(), nullable=False)

    def __repr__(self):
        return f"<ArticleFeedback(article_id={self.article_id}, rating={self.rating})>"


def init_database(database_url: str) -> None:
    """Initialize database tables.

    Args:
        database_url: SQLAlchemy database URL

    Example:
        >>> init_database("sqlite:///./newsletter_monitor.db")
    """
    engine = create_engine(database_url, echo=False)
    Base.metadata.create_all(engine)


def get_engine(database_url: str) -> Engine:
    """Get SQLAlchemy engine instance.

    Args:
        database_url: SQLAlchemy database URL

    Returns:
        SQLAlchemy engine instance

    Example:
        >>> engine = get_engine("sqlite:///./newsletter_monitor.db")
    """
    return create_engine(database_url, echo=False)
