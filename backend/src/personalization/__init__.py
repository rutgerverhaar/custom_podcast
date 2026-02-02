"""Personalization module for user preferences and article recommendations.

This module provides:
- User preference management (onboarding, tiers, learning)
- Article extraction from newsletters
- Semantic matching and relevance scoring
- Feedback collection and preference adaptation
"""

from .relevance_scorer import RelevanceScorer
from .recommendations import run_recommendations, check_recommendations_available
from .preference_learner import PreferenceLearner, run_preference_learning

# Predefined topic categories for user preferences
PREDEFINED_TOPICS: list[str] = [
    "AI & Machine Learning",
    "Software Development / Programming",
    "Cloud & DevOps (AWS, Azure, GCP)",
    "Cybersecurity",
    "Data Science & Analytics",
    "Startups & Entrepreneurship",
    "Product Management",
    "Web Development (Frontend/Backend)",
    "Mobile Development",
    "Blockchain / Web3",
    "Hardware / IoT",
    "Career / Tech Industry News",
]

__all__ = [
    "PREDEFINED_TOPICS",
    "RelevanceScorer",
    "run_recommendations",
    "check_recommendations_available",
    "PreferenceLearner",
    "run_preference_learning",
]
