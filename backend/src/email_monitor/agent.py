"""Newsletter classification agent using Gemini 2.0 Flash."""

import google.generativeai as genai
from dataclasses import dataclass
from typing import Literal
from loguru import logger

from .gmail_client import Email


@dataclass
class ClassificationResult:
    """Newsletter classification result.

    Attributes:
        is_newsletter: True if email is a tech/AI newsletter
        confidence: Classification confidence level (HIGH/MEDIUM/LOW)
        reason: Human-readable explanation for the classification
    """

    is_newsletter: bool
    confidence: Literal["HIGH", "MEDIUM", "LOW"]
    reason: str


class NewsletterAgent:
    """AI agent for classifying tech/AI newsletters using Gemini."""

    # Classification prompt template
    CLASSIFICATION_PROMPT = """You are an AI assistant that identifies tech and AI-related newsletters.

Analyze this email and determine if it's a tech/AI newsletter.

Email Details:
- Sender: {sender}
- Subject: {subject}
- Body Preview: {body_preview}

A tech/AI newsletter typically:
- Comes from known tech publications (TechCrunch, Wired, MIT Tech Review, etc.)
- Has regular sending patterns (weekly, daily digests)
- Contains curated tech/AI news, updates, or insights
- Has newsletter-style formatting (sections, links, summaries)

NOT a newsletter:
- Personal emails
- Transactional emails (receipts, confirmations)
- Marketing/promotional emails for products
- Social media notifications
- One-time announcements

Respond ONLY with this exact format:
DECISION: [YES or NO]
CONFIDENCE: [HIGH, MEDIUM, or LOW]
REASON: [One sentence explanation]

Example responses:
DECISION: YES
CONFIDENCE: HIGH
REASON: Sender is TechCrunch with weekly digest subject line

DECISION: NO
CONFIDENCE: HIGH
REASON: This is a transactional order confirmation email

Now analyze the email above:"""

    def __init__(self, api_key: str, model: str = "gemini-2.0-flash", temperature: float = 0.1):
        """Initialize newsletter classification agent.

        Args:
            api_key: Google Gemini API key
            model: Gemini model to use for classification (e.g., "gemini-2.0-flash")
            temperature: LLM temperature (0.0-1.0, lower = more deterministic)

        Example:
            >>> from src.config import settings
            >>> agent = NewsletterAgent(
            ...     api_key=settings.gemini_api_key,
            ...     model=settings.agent_model,
            ...     temperature=settings.agent_temperature
            ... )
        """
        self.temperature = temperature

        # Ensure model name has "models/" prefix for API
        if not model.startswith("models/"):
            model = f"models/{model}"

        self.model_name = model

        # Configure Gemini API
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel(model)

        logger.info(f"Initialized NewsletterAgent with model={model}, temp={temperature}")

    def classify_email(self, email: Email) -> ClassificationResult:
        """Classify an email as tech/AI newsletter or not.

        Args:
            email: Email object to classify

        Returns:
            ClassificationResult with decision, confidence, and reasoning

        Raises:
            ValueError: If API response format is invalid
            Exception: If API call fails

        Example:
            >>> agent = NewsletterAgent(api_key="...")
            >>> email = Email(...)
            >>> result = agent.classify_email(email)
            >>> if result.is_newsletter:
            ...     print(f"Newsletter detected: {result.reason}")
        """
        try:
            # Build classification prompt
            prompt = self.CLASSIFICATION_PROMPT.format(
                sender=email.sender,
                subject=email.subject,
                body_preview=email.body_preview[:500],  # Limit to 500 chars for API efficiency
            )

            logger.debug(f"Classifying email from {email.sender}: {email.subject}")

            # Call Gemini API
            response = self.model.generate_content(
                prompt,
                generation_config=genai.types.GenerationConfig(
                    temperature=self.temperature,
                    max_output_tokens=100,  # Short structured response
                ),
            )

            # Parse response
            if not response or not hasattr(response, 'text') or response.text is None:
                raise ValueError("Empty or invalid response from Gemini API")

            response_text = response.text.strip()
            logger.debug(f"Gemini response: {response_text}")

            result = self._parse_response(response_text)

            logger.info(
                f"Classification: {email.sender} -> "
                f"{'NEWSLETTER' if result.is_newsletter else 'NOT_NEWSLETTER'} "
                f"({result.confidence})"
            )

            return result

        except Exception as e:
            logger.error(f"Classification failed for {email.sender}: {e}")
            raise

    def _parse_response(self, response_text: str) -> ClassificationResult:
        """Parse Gemini API response into ClassificationResult.

        Args:
            response_text: Raw text response from Gemini

        Returns:
            ClassificationResult object

        Raises:
            ValueError: If response format is invalid
        """
        lines = response_text.strip().split("\n")
        parsed = {}

        for line in lines:
            line = line.strip()
            if not line:
                continue

            if ":" in line:
                key, value = line.split(":", 1)
                parsed[key.strip().upper()] = value.strip()

        # Validate required fields
        if "DECISION" not in parsed or "CONFIDENCE" not in parsed or "REASON" not in parsed:
            raise ValueError(f"Invalid response format. Missing required fields: {response_text}")

        # Parse decision
        decision = parsed["DECISION"].upper()
        if decision not in ["YES", "NO"]:
            raise ValueError(f"Invalid DECISION value: {decision}")

        is_newsletter = decision == "YES"

        # Parse confidence
        confidence = parsed["CONFIDENCE"].upper()
        if confidence not in ["HIGH", "MEDIUM", "LOW"]:
            raise ValueError(f"Invalid CONFIDENCE value: {confidence}")

        # Get reason
        reason = parsed["REASON"]

        return ClassificationResult(
            is_newsletter=is_newsletter,
            confidence=confidence,  # type: ignore
            reason=reason,
        )
