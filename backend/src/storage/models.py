"""SQLAlchemy data models for newsletter storage."""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, create_engine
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
