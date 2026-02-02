"""Example: Using the relevance scorer to score articles (Phase 8D).

This demonstrates:
1. Loading user profile and unscored articles from database
2. Calculating relevance scores based on topic matching
3. Updating articles with computed scores
4. Querying high-relevance articles

Usage:
    cd backend
    uv run python -m examples.use_relevance_scorer
    uv run python -m examples.use_relevance_scorer --rescore-all
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.config import settings
from src.storage.repository import NewsletterRepository
from src.personalization import RelevanceScorer


def score_articles_example():
    """Score articles based on user interests."""
    # Setup database connection
    engine = create_engine(settings.database_url)
    Session = sessionmaker(bind=engine)
    session = Session()

    try:
        # Initialize database tables if they don't exist
        from src.storage.models import Base
        Base.metadata.create_all(engine)
        repo = NewsletterRepository(session)
        scorer = RelevanceScorer()

        # 1. Get user profile
        profile = repo.get_user_profile()
        if not profile:
            print("ERROR: No user profile found. Run onboarding first:")
            print("   uv run python -m src.main --onboarding")
            return

        print(f"OK: Loaded profile for: {profile.user_id}")
        print(f"  - HIGH priority: {profile.interests.get('high', [])}")
        print(f"  - MEDIUM priority: {profile.interests.get('medium', [])}")
        print(f"  - LOW priority: {profile.interests.get('low', [])}")
        print()

        # 2. Get articles without scores
        unscored = repo.get_articles_without_scores()
        if not unscored:
            print("OK: All articles have been scored!")
            print()
        else:
            print(f"- Found {len(unscored)} unscored articles")
            print()

            # 3. Score each article
            for article in unscored:
                score = scorer.calculate_score(article, profile)
                repo.update_article_score(article.id, score)

                print(f"Article: {article.title[:60]}")
                print(f"Topics: {', '.join(article.topics)}")
                print(f"Score: {score:.1f}/100")
                print(scorer.explain_score(article, profile))
                print()

            print(f"OK: Scored {len(unscored)} articles")
            print()

        # 4. Show high-relevance articles
        threshold = 50.0
        high_scoring = repo.get_articles_above_threshold(threshold=threshold)

        print(f"* High-relevance articles (score >= {threshold}):")
        print()

        if not high_scoring:
            print(f"  No articles above {threshold} threshold")
        else:
            for article in high_scoring[:10]:  # Top 10
                print(f"  [{article.relevance_score:.0f}] {article.title[:60]}")
                print(f"      Topics: {', '.join(article.topics)}")
                if article.url:
                    print(f"      URL: {article.url}")
                print()

        # 5. Batch scoring example
        all_articles = repo.get_all_newsletters(limit=5)
        if all_articles:
            print("+ Batch scoring example (last 5 newsletters):")
            print()

            for newsletter in all_articles:
                articles = repo.get_articles_by_newsletter(newsletter.id)
                if articles:
                    scores = scorer.score_multiple_articles(articles, profile)
                    avg_score = sum(scores.values()) / len(scores)

                    print(f"Newsletter: {newsletter.subject[:60]}")
                    print(f"  Articles: {len(articles)}")
                    print(f"  Avg Score: {avg_score:.1f}/100")
                    print()

    finally:
        session.close()


def rescore_all_articles():
    """Rescore all articles (useful after changing interests)."""
    engine = create_engine(settings.database_url)
    Session = sessionmaker(bind=engine)
    session = Session()

    try:
        # Initialize database tables if they don't exist
        from src.storage.models import Base
        Base.metadata.create_all(engine)
        repo = NewsletterRepository(session)
        scorer = RelevanceScorer()

        profile = repo.get_user_profile()
        if not profile:
            print("ERROR: No user profile found")
            return

        # Get all newsletters
        newsletters = repo.get_all_newsletters(limit=1000)
        total_articles = 0

        print(f"> Rescoring all articles based on updated interests...")
        print()

        for newsletter in newsletters:
            articles = repo.get_articles_by_newsletter(newsletter.id)

            for article in articles:
                score = scorer.calculate_score(article, profile)
                repo.update_article_score(article.id, score)
                total_articles += 1

        print(f"OK: Rescored {total_articles} articles")

    finally:
        session.close()


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "--rescore-all":
        rescore_all_articles()
    else:
        score_articles_example()
