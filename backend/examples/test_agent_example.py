"""Example usage of NewsletterAgent for manual testing.

This example demonstrates how to use the NewsletterAgent to classify emails.

Run with: uv run python examples/test_agent_example.py
"""

from datetime import datetime
from src.config import settings
from src.email_monitor import NewsletterAgent, Email


def main():
    """Example: Classify sample emails using NewsletterAgent."""

    print("NewsletterAgent Example")
    print("=" * 50)

    # Initialize agent
    print("\n1. Initializing agent...")
    agent = NewsletterAgent(
        api_key=settings.gemini_api_key,
        model=settings.agent_model,
        temperature=settings.agent_temperature,
    )
    print(f"   Agent ready (model: {agent.model_name})")

    # Example emails to classify
    sample_emails = [
        Email(
            message_id="example-1",
            sender="newsletter@techcrunch.com",
            subject="TechCrunch Daily: AI Startups Raise $2B",
            received_date=datetime.now(),
            body_preview="Today's top stories: OpenAI launches new model, Tesla AI advances, and startup funding roundup...",
        ),
        Email(
            message_id="example-2",
            sender="noreply@amazon.com",
            subject="Your order has shipped",
            received_date=datetime.now(),
            body_preview="Your order #123-4567890 has been shipped. Track your package...",
        ),
        Email(
            message_id="example-3",
            sender="andrew@deeplearning.ai",
            subject="The Batch - January 31, 2026",
            received_date=datetime.now(),
            body_preview="This week: Transformers improve efficiency, new computer vision benchmarks, and ethical AI debates...",
        ),
    ]

    # Classify each email
    print(f"\n2. Classifying {len(sample_emails)} emails...")
    print("-" * 50)

    for i, email in enumerate(sample_emails, 1):
        print(f"\nEmail {i}:")
        print(f"  From: {email.sender}")
        print(f"  Subject: {email.subject}")

        try:
            result = agent.classify_email(email)

            print(f"  Result: {'NEWSLETTER' if result.is_newsletter else 'NOT NEWSLETTER'}")
            print(f"  Confidence: {result.confidence}")
            print(f"  Reason: {result.reason}")

        except Exception as e:
            print(f"  ERROR: {e}")

    print("\n" + "=" * 50)
    print("Example complete!")
    print("\nNote: This uses real API calls and counts against your quota.")
    print("Free tier: 1,500 requests/day for gemini-2.0-flash")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\nERROR: {e}")
        print("\nPossible issues:")
        print("  1. Check .env file has GEMINI_API_KEY")
        print("  2. Verify API quota is not exceeded")
        print("  3. Check internet connection")
        exit(1)
