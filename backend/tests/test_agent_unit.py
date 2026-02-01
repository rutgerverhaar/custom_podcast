"""Unit tests for NewsletterAgent (no API calls required).

Run with: uv run python -m tests.test_agent_unit
"""

from datetime import datetime
from src.config import settings
from src.email_monitor import NewsletterAgent, Email


def test_agent_unit():
    """Test agent initialization and response parsing without API calls."""

    print("Testing NewsletterAgent (Unit Tests)...")

    # Test 1: Agent initialization
    print("\n1. Testing agent initialization...")
    agent = NewsletterAgent(
        api_key=settings.gemini_api_key,
        model=settings.agent_model,
        temperature=settings.agent_temperature,
    )
    assert agent.model_name == f"models/{settings.agent_model}"
    assert agent.temperature == settings.agent_temperature
    print("   [OK] Agent initialized correctly")
    print(f"       Model: {agent.model_name}")
    print(f"       Temperature: {agent.temperature}")

    # Test 2: Response parsing - YES decision
    print("\n2. Testing response parsing - Newsletter (YES)...")
    response_yes = """DECISION: YES
CONFIDENCE: HIGH
REASON: TechCrunch is a known tech publication with weekly digest format"""

    result = agent._parse_response(response_yes)
    assert result.is_newsletter is True
    assert result.confidence == "HIGH"
    assert "TechCrunch" in result.reason
    print("   [OK] Correctly parsed YES decision")
    print(f"       is_newsletter: {result.is_newsletter}")
    print(f"       confidence: {result.confidence}")
    print(f"       reason: {result.reason}")

    # Test 3: Response parsing - NO decision
    print("\n3. Testing response parsing - Not a newsletter (NO)...")
    response_no = """DECISION: NO
CONFIDENCE: HIGH
REASON: This is a transactional order confirmation email"""

    result = agent._parse_response(response_no)
    assert result.is_newsletter is False
    assert result.confidence == "HIGH"
    assert "transactional" in result.reason.lower()
    print("   [OK] Correctly parsed NO decision")

    # Test 4: Response parsing - MEDIUM confidence
    print("\n4. Testing response parsing - Medium confidence...")
    response_medium = """DECISION: YES
CONFIDENCE: MEDIUM
REASON: Looks like a newsletter but sender is not well-known"""

    result = agent._parse_response(response_medium)
    assert result.is_newsletter is True
    assert result.confidence == "MEDIUM"
    print("   [OK] Correctly parsed MEDIUM confidence")

    # Test 5: Response parsing - LOW confidence
    print("\n5. Testing response parsing - Low confidence...")
    response_low = """DECISION: NO
CONFIDENCE: LOW
REASON: Insufficient information to determine newsletter status"""

    result = agent._parse_response(response_low)
    assert result.is_newsletter is False
    assert result.confidence == "LOW"
    print("   [OK] Correctly parsed LOW confidence")

    # Test 6: Invalid response format - missing field
    print("\n6. Testing invalid response handling - missing field...")
    invalid_response = """DECISION: YES
REASON: Missing confidence field"""

    try:
        agent._parse_response(invalid_response)
        print("   [FAIL] Should have raised ValueError")
        assert False
    except ValueError as e:
        assert "Missing required fields" in str(e)
        print(f"   [OK] Correctly raised ValueError: {e}")

    # Test 7: Invalid response format - bad decision value
    print("\n7. Testing invalid response handling - bad DECISION value...")
    invalid_decision = """DECISION: MAYBE
CONFIDENCE: HIGH
REASON: Testing invalid decision"""

    try:
        agent._parse_response(invalid_decision)
        print("   [FAIL] Should have raised ValueError")
        assert False
    except ValueError as e:
        assert "Invalid DECISION value" in str(e)
        print(f"   [OK] Correctly raised ValueError: {e}")

    # Test 8: Invalid response format - bad confidence value
    print("\n8. Testing invalid response handling - bad CONFIDENCE value...")
    invalid_confidence = """DECISION: YES
CONFIDENCE: VERY_HIGH
REASON: Testing invalid confidence"""

    try:
        agent._parse_response(invalid_confidence)
        print("   [FAIL] Should have raised ValueError")
        assert False
    except ValueError as e:
        assert "Invalid CONFIDENCE value" in str(e)
        print(f"   [OK] Correctly raised ValueError: {e}")

    # Test 9: Model name normalization
    print("\n9. Testing model name normalization...")
    agent_without_prefix = NewsletterAgent(
        api_key=settings.gemini_api_key,
        model="gemini-2.0-flash",
        temperature=0.1,
    )
    assert agent_without_prefix.model_name == "models/gemini-2.0-flash"

    agent_with_prefix = NewsletterAgent(
        api_key=settings.gemini_api_key,
        model="models/gemini-2.0-flash",
        temperature=0.1,
    )
    assert agent_with_prefix.model_name == "models/gemini-2.0-flash"
    print("   [OK] Model name normalized correctly")

    print("\n[PASS] All unit tests passed!")
    print(f"\nSummary:")
    print(f"  - Agent initialization: OK")
    print(f"  - Response parsing (YES/NO): OK")
    print(f"  - Confidence levels (HIGH/MEDIUM/LOW): OK")
    print(f"  - Error handling: OK")
    print(f"  - Model name normalization: OK")


if __name__ == "__main__":
    try:
        test_agent_unit()
    except AssertionError as e:
        print(f"\n[FAIL] Test assertion failed: {e}")
        exit(1)
    except Exception as e:
        print(f"\n[ERROR] Test error: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
