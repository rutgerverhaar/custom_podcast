"""Email monitoring module."""

from .gmail_client import GmailClient, Email
from .agent import NewsletterAgent, ClassificationResult
from .processor import EmailProcessor, ProcessingStats

__all__ = [
    "GmailClient",
    "Email",
    "NewsletterAgent",
    "ClassificationResult",
    "EmailProcessor",
    "ProcessingStats",
]
