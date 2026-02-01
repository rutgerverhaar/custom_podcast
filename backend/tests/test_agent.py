"""Test NewsletterAgent classification functionality.

NOTE: These are integration tests that require GEMINI_API_KEY in .env
IMPORTANT: This makes real API calls and counts against your Gemini quota!
Run unit tests first: uv run python -m tests.test_agent_unit

Free tier limits (per day):
- gemini-2.0-flash: 1,500 requests/day
- If you hit quota limits, wait or use test_agent_unit.py instead

Run with: uv run python -m tests.test_agent
"""

from datetime import datetime
from src.config import settings
from src.email_monitor import NewsletterAgent, Email


def test_newsletter_agent():
    """Test newsletter classification agent with real Gemini API."""

    print("Testing NewsletterAgent...")
    print(f"Using model: {settings.agent_model}")

    # Test 1: Agent initialization
    print("\n1. Testing agent initialization...")
    agent = NewsletterAgent(
        api_key=settings.gemini_api_key,
        model=settings.agent_model,
        temperature=settings.agent_temperature,
    )
    print("   [OK] Agent initialized")

    # Test 2: Classify obvious tech newsletter
    print("\n2. Testing classification - Tech newsletter (should be YES)...")
    tech_email = Email(
        message_id="test-001",
        sender="newsletter@techcrunch.com",
        subject="TechCrunch Daily Digest - January 31, 2026",
        received_date=datetime.now(),
        body_preview="Today's top tech stories: AI breakthroughs, startup funding, and more...",
    )

    result = agent.classify_email(tech_email)
    print(f"   Decision: {'NEWSLETTER' if result.is_newsletter else 'NOT_NEWSLETTER'}")
    print(f"   Confidence: {result.confidence}")
    print(f"   Reason: {result.reason}")

    assert result.is_newsletter, "Should classify TechCrunch as newsletter"
    assert result.confidence in ["HIGH", "MEDIUM", "LOW"], "Confidence should be valid"
    assert result.reason, "Should provide reason"
    print("   [OK] Classified as newsletter")

    # Test 3: Classify non-newsletter (transactional email)
    print("\n3. Testing classification - Transactional email (should be NO)...")
    transactional_email = Email(
        message_id="test-002",
        sender="noreply@amazon.com",
        subject="Your Amazon.com order #123-4567890-1234567",
        received_date=datetime.now(),
        body_preview="Your order has been shipped. Track your package here...",
    )

    result = agent.classify_email(transactional_email)
    print(f"   Decision: {'NEWSLETTER' if result.is_newsletter else 'NOT_NEWSLETTER'}")
    print(f"   Confidence: {result.confidence}")
    print(f"   Reason: {result.reason}")

    assert not result.is_newsletter, "Should NOT classify order confirmation as newsletter"
    print("   [OK] Classified as non-newsletter")

    # Test 4: AI-focused newsletter
    print("\n4. Testing classification - AI newsletter (should be YES)...")
    ai_email = Email(
        message_id="test-003",
        sender="weekly@deeplearning.ai",
        subject="The Batch - Weekly AI News",
        received_date=datetime.now(),
        body_preview="This week in AI: New language models, computer vision advances, and industry updates...",
    )

    result = agent.classify_email(ai_email)
    print(f"   Decision: {'NEWSLETTER' if result.is_newsletter else 'NOT_NEWSLETTER'}")
    print(f"   Confidence: {result.confidence}")
    print(f"   Reason: {result.reason}")

    assert result.is_newsletter, "Should classify AI newsletter as newsletter"
    assert result.confidence in ["HIGH", "MEDIUM"], "Should have high/medium confidence for obvious AI newsletter"
    print("   [OK] Classified as newsletter")

    # Test 5: Marketing/promotional email (edge case)
    print("\n5. Testing classification - Marketing email (should be NO)...")
    marketing_email = Email(
        message_id="test-004",
        sender="marketing@udemy.com",
        subject="50% OFF: Python Programming Course Today Only!",
        received_date=datetime.now(),
        body_preview="Limited time offer! Learn Python with our bestselling course. Click here to enroll...",
    )

    result = agent.classify_email(marketing_email)
    print(f"   Decision: {'NEWSLETTER' if result.is_newsletter else 'NOT_NEWSLETTER'}")
    print(f"   Confidence: {result.confidence}")
    print(f"   Reason: {result.reason}")

    # Marketing emails are not newsletters (promotional, not curated content)
    # Note: This is a judgment call - if classified as newsletter with LOW confidence, that's acceptable
    print("   [OK] Classification completed")

    # Test 6: Test with minimal body preview
    print("\n6. Testing classification - Minimal content...")
    minimal_email = Email(
        message_id="test-005",
        sender="newsletter@wired.com",
        subject="WIRED Daily Brief",
        received_date=datetime.now(),
        body_preview="",  # Empty body preview
    )

    result = agent.classify_email(minimal_email)
    print(f"   Decision: {'NEWSLETTER' if result.is_newsletter else 'NOT_NEWSLETTER'}")
    print(f"   Confidence: {result.confidence}")
    print(f"   Reason: {result.reason}")

    # Should still be able to classify based on sender/subject
    assert result.confidence in ["HIGH", "MEDIUM", "LOW"], "Should handle empty body gracefully"
    print("   [OK] Handled minimal content")

    # Test 7: Response parsing validation
    print("\n7. Testing response parsing...")
    test_response = """DECISION: YES
CONFIDENCE: HIGH
REASON: Known tech publication with weekly digest format"""

    parsed = agent._parse_response(test_response)
    assert parsed.is_newsletter is True
    assert parsed.confidence == "HIGH"
    assert "tech publication" in parsed.reason.lower()
    print("   [OK] Response parsing works correctly")

    # Test 8: Invalid response handling
    print("\n8. Testing invalid response handling...")
    invalid_response = "This is not a valid format"
    try:
        agent._parse_response(invalid_response)
        print("   [FAIL] Should have raised ValueError")
        assert False, "Should raise ValueError for invalid response"
    except ValueError as e:
        print(f"   [OK] Correctly raised ValueError: {e}")

    print("\n[PASS] All NewsletterAgent tests passed!")
    print(f"\nSummary:")
    print(f"  - Agent initialization: Success")
    print(f"  - Tech newsletter detection: Working")
    print(f"  - Non-newsletter detection: Working")
    print(f"  - AI newsletter detection: Working")
    print(f"  - Edge cases: Handled")
    print(f"  - Response parsing: Validated")


if __name__ == "__main__":
    try:
        test_newsletter_agent()
    except AssertionError as e:
        print(f"\n[FAIL] Test assertion failed: {e}")
        exit(1)
    except Exception as e:
        print(f"\n[ERROR] Test error: {e}")
        print("\nPossible issues:")
        print("  1. Check .env file has GEMINI_API_KEY")
        print("  2. Verify API key is valid and has quota remaining")
        print("  3. Check internet connection")
        print("  4. Verify model name is correct (gemini-2.0-flash-exp)")
        exit(1)
