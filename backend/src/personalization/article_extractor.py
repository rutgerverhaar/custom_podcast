"""Article extraction from newsletters using Gemini AI.

Extracts article metadata (title, summary, URL, topics) from newsletter content.
"""

import json
import re
import time
from random import uniform
from typing import Optional
from dataclasses import dataclass
from loguru import logger
import google.generativeai as genai

from . import PREDEFINED_TOPICS


@dataclass
class ExtractedArticle:
    """Extracted article data structure."""
    
    title: str
    summary: str
    url: Optional[str]
    topics: list[str]


class ArticleExtractor:
    """Extract article information from newsletters using Gemini AI.
    
    Two modes of operation:
    
    1. **Agentic Mode (use_fuzzy_matching=False, default):**
       - Trust Gemini to return exact predefined topic names
       - More dynamic, lets AI handle edge cases
       - Prompt is more directive about using exact categories
       - Recommended for: development, experimentation, newer AI models
    
    2. **Defensive Mode (use_fuzzy_matching=True):**
       - Apply post-processing rules to normalize topic variations
       - More predictable, handles AI inconsistencies
       - Catches variations like "ML" → "AI & Machine Learning"
       - Recommended for: production, older models, critical applications
    
    WARNING: This class uses google.generativeai.configure() which sets global state.
    Do not create multiple instances with different API keys in the same process as they
    will interfere with each other. For multi-user scenarios, use separate processes.
    """
    
    # Class constants
    DEFAULT_CONTENT_LIMIT = 2000  # Characters to send to Gemini for efficiency
    DEFAULT_MAX_RETRIES = 3  # Retries for rate limit errors
    
    # Fuzzy topic matching rules - ONLY used when use_fuzzy_matching=True (defensive mode)
    # In agentic mode (default), these rules are ignored and AI output is trusted directly.
    # Ordered from most specific to least specific to avoid false matches.
    FUZZY_MATCHING_RULES = {
        "Mobile Development": ["mobile", "ios", "android", "app dev", "swift", "kotlin"],
        "AI & Machine Learning": ["ai", "ml", "machine learning", "llm", "gpt", "neural", "deep learning"],
        "Web Development (Frontend/Backend)": ["web dev", "frontend", "backend", "html", "css", "javascript", "react", "vue"],
        "Data Science & Analytics": ["data science", "analytics", "data analysis", "visualization"],
        "Cloud & DevOps (AWS, Azure, GCP)": ["cloud", "aws", "azure", "gcp", "devops", "kubernetes", "docker"],
        "Blockchain / Web3": ["blockchain", "web3", "crypto", "ethereum", "nft"],
        "Cybersecurity": ["security", "cyber", "infosec", "vulnerability"],
        "Hardware / IoT": ["hardware", "iot", "embedded", "raspberry pi", "arduino"],
        "Product Management": ["product management", "product manager", "pm", "roadmap"],
        "Startups & Entrepreneurship": ["startup", "entrepreneur", "founder", "venture"],
        "Software Development / Programming": ["programming", "software dev", "coding", "development"],
        "Career / Tech Industry News": ["career", "job", "tech industry", "hiring", "interview"],
    }
    
    def __init__(
        self, 
        api_key: str, 
        model: str = "gemini-1.5-flash", 
        temperature: float = 0.1,
        content_limit: int = DEFAULT_CONTENT_LIMIT,
        max_retries: int = DEFAULT_MAX_RETRIES,
        use_fuzzy_matching: bool = False,
    ):
        """Initialize article extractor.
        
        Args:
            api_key: Gemini API key (required, non-empty)
            model: Gemini model name
            temperature: Generation temperature (0.0-1.0)
            content_limit: Max characters to send to Gemini
            max_retries: Max retry attempts for rate limit errors
            use_fuzzy_matching: If True, apply fuzzy matching rules to normalize topics.
                               If False (default), trust Gemini's topic extraction fully.
                               Recommended: False for agentic behavior, True for production safety.
            
        Raises:
            ValueError: If api_key is empty or temperature is out of range
        """
        # Input validation
        if not api_key or not api_key.strip():
            raise ValueError("API key cannot be empty")
        
        if not 0.0 <= temperature <= 1.0:
            raise ValueError(f"Temperature must be between 0.0 and 1.0, got {temperature}")
        
        if content_limit <= 0:
            raise ValueError(f"Content limit must be positive, got {content_limit}")
        
        if max_retries < 1:
            raise ValueError(f"Max retries must be at least 1, got {max_retries}")
        
        self.api_key = api_key
        self.model_name = model
        self.temperature = temperature
        self.content_limit = content_limit
        self.max_retries = max_retries
        self.use_fuzzy_matching = use_fuzzy_matching
        
        # Configure Gemini (global state - see class docstring warning)
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel(model)
        
        matching_mode = "fuzzy matching enabled" if use_fuzzy_matching else "agentic (trust AI)"
        logger.info(f"ArticleExtractor initialized with {model} (content_limit={content_limit}, max_retries={max_retries}, mode={matching_mode})")
    
    def _build_extraction_prompt(self, content: str, subject: str = "") -> str:
        """Build Gemini prompt for article extraction.
        
        Args:
            content: Newsletter content (body text)
            subject: Newsletter subject line
            
        Returns:
            Formatted prompt string
        """
        topics_list = "\n  ".join(f"- {topic}" for topic in PREDEFINED_TOPICS)
        
        # Adjust prompt based on whether fuzzy matching is enabled
        if self.use_fuzzy_matching:
            # With fuzzy matching: allow variations, post-processing will normalize
            topic_instructions = f"""Topic Guidelines:
- Use these predefined categories when possible:
  {topics_list}
- You may use variations (e.g., "ML", "LLMs", "AWS") - they will be normalized
- If content doesn't fit any predefined category, add new descriptive topics
- Include 2-5 topics per article that best describe the content"""
        else:
            # Without fuzzy matching: be strict, trust AI to get it right
            topic_instructions = f"""Topic Guidelines:
- IMPORTANT: Use ONLY these exact predefined categories (match the text exactly):
  {topics_list}
- Match article content to the most relevant categories from the list above
- If content truly doesn't fit ANY predefined category, you may add 1 new descriptive topic
- Include 2-5 topics per article that best describe the content
- Return the exact category names as listed above (including capitalization and punctuation)"""
        
        prompt = f"""You are extracting article information from a newsletter.

Newsletter Subject: {subject}
Newsletter Content:
{content[:self.content_limit]}  

Extract the following as JSON:
{{
  "title": "Article headline or newsletter subject",
  "summary": "2-3 sentence description of the main content",
  "url": "Full article URL if present, otherwise null",
  "topics": ["Topic1", "Topic2"]
}}

{topic_instructions}

For single-article newsletters:
- Use the newsletter subject as title if no clear article title exists
- Extract summary from the opening paragraphs
- Look for article URLs in the content

Output only valid JSON, no other text or markdown code blocks."""
        
        return prompt
    
    def _clean_json_response(self, response: str) -> str:
        """Clean Gemini response to extract valid JSON.
        
        Args:
            response: Raw Gemini response
            
        Returns:
            Cleaned JSON string
        """
        # Remove markdown code blocks if present
        response = re.sub(r'```json\s*', '', response)
        response = re.sub(r'```\s*$', '', response)
        response = response.strip()
        
        # Extract first complete JSON object with balanced braces
        # This handles nested JSON like {"title": "Test", "meta": {"author": "John"}}
        start_idx = response.find('{')
        if start_idx == -1:
            return response
        
        brace_count = 0
        for i, char in enumerate(response[start_idx:], start=start_idx):
            if char == '{':
                brace_count += 1
            elif char == '}':
                brace_count -= 1
                if brace_count == 0:
                    return response[start_idx:i+1]
        
        # Fallback to greedy regex if no balanced match found
        json_match = re.search(r'\{[\s\S]*\}', response)
        return json_match.group(0) if json_match else response
    
    def _match_topics_to_predefined(self, topics: list[str]) -> list[str]:
        """Match extracted topics to predefined categories using fuzzy matching.
        
        Args:
            topics: List of extracted topic strings
            
        Returns:
            List of matched/filtered topics (deduplicated, order preserved)
        """
        matched = []
        
        for topic in topics:
            topic_lower = topic.lower()
            
            # Direct match
            if topic in PREDEFINED_TOPICS:
                matched.append(topic)
                continue
            
            # Fuzzy matching using rules dictionary
            found = False
            for predefined_topic, keywords in self.FUZZY_MATCHING_RULES.items():
                if any(keyword in topic_lower for keyword in keywords):
                    if predefined_topic not in matched:
                        matched.append(predefined_topic)
                        found = True
                        break
            
            # Keep non-predefined topics too
            if not found:
                matched.append(topic)
        
        # Remove duplicates while preserving order
        seen = set()
        result = []
        for t in matched:
            if t not in seen:
                seen.add(t)
                result.append(t)
        
        return result
    
    def _call_gemini_with_retry(self, prompt: str) -> Optional[str]:
        """Call Gemini API with exponential backoff retry logic.
        
        Args:
            prompt: The prompt to send to Gemini
            
        Returns:
            Response text or None if all retries failed
        """
        for attempt in range(self.max_retries):
            try:
                response = self.model.generate_content(
                    prompt,
                    generation_config=genai.GenerationConfig(
                        temperature=self.temperature,
                        max_output_tokens=1024,
                    ),
                )
                
                # Validate response
                if not response or not hasattr(response, 'text') or not response.text:
                    logger.warning(f"Empty or invalid response from Gemini (attempt {attempt + 1}/{self.max_retries})")
                    if attempt < self.max_retries - 1:
                        time.sleep(1)  # Short wait before retry
                        continue
                    return None
                
                return response.text
                
            except Exception as e:
                error_msg = str(e).lower()
                
                # Check if it's a retryable error (rate limit, quota, transient network)
                is_retryable = any(
                    keyword in error_msg 
                    for keyword in ["429", "quota", "rate limit", "too many requests", "timeout"]
                )
                
                if is_retryable and attempt < self.max_retries - 1:
                    # Exponential backoff with jitter
                    wait_time = (2 ** attempt) + uniform(0, 1)
                    logger.warning(
                        f"Retryable error encountered: {e}. "
                        f"Retrying in {wait_time:.2f}s... (attempt {attempt + 1}/{self.max_retries})"
                    )
                    time.sleep(wait_time)
                    continue
                else:
                    # Non-retryable error or final attempt
                    logger.error(f"Gemini API call failed: {e}")
                    if attempt == self.max_retries - 1:
                        logger.error(f"All {self.max_retries} retry attempts exhausted")
                    raise
        
        return None
    
    def extract_article(
        self,
        content: str,
        subject: str = "",
    ) -> Optional[ExtractedArticle]:
        """Extract article information from newsletter content.
        
        Args:
            content: Newsletter body content
            subject: Newsletter subject line
            
        Returns:
            ExtractedArticle object or None if extraction fails
            
        Example:
            >>> extractor = ArticleExtractor(api_key="...")
            >>> article = extractor.extract_article(
            ...     content="GPT-5 has been released...",
            ...     subject="AI Weekly Newsletter"
            ... )
            >>> print(article.title)
            "GPT-5 Released"
        """
        try:
            # Build prompt
            prompt = self._build_extraction_prompt(content, subject)
            
            # Call Gemini with retry logic
            logger.debug(f"Extracting article from newsletter: {subject[:50]}...")
            response_text = self._call_gemini_with_retry(prompt)
            
            if not response_text:
                logger.warning("No response from Gemini after retries")
                return None
            
            # Parse response
            raw_json = self._clean_json_response(response_text)
            data = json.loads(raw_json)
            
            # Validate required fields
            if "title" not in data or "topics" not in data:
                logger.warning(f"Missing required fields in extraction: {data}")
                return None
            
            # Process topics based on configuration
            if self.use_fuzzy_matching:
                # Apply fuzzy matching to normalize topics
                topics = self._match_topics_to_predefined(data["topics"])
                logger.debug(f"Applied fuzzy matching: {data['topics']} -> {topics}")
            else:
                # Trust AI output directly (agentic mode)
                topics = data["topics"]
                logger.debug(f"Using AI topics directly (agentic mode): {topics}")
            
            # Ensure at least one topic
            if not topics:
                topics = ["Career / Tech Industry News"]  # Default fallback
                logger.warning("No topics extracted, using fallback")
            
            article = ExtractedArticle(
                title=data["title"],
                summary=data.get("summary", ""),
                url=data.get("url"),
                topics=topics,
            )
            
            logger.info(f"Extracted article: {article.title[:50]}... | Topics: {', '.join(topics)}")
            return article
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON from Gemini response: {e}")
            if 'response_text' in locals() and response_text:
                logger.debug(f"Raw response (first 500 chars): {response_text[:500]}")
            logger.exception("JSON parse traceback:")
            return None
        except Exception as e:
            logger.error(f"Article extraction failed: {e}")
            logger.exception("Full traceback:")
            return None
    
    def extract_from_newsletter(
        self,
        newsletter_content: str,
        newsletter_subject: str,
    ) -> Optional[ExtractedArticle]:
        """Extract article from newsletter (convenience wrapper).
        
        Args:
            newsletter_content: Newsletter body preview or full content
            newsletter_subject: Newsletter subject line
            
        Returns:
            ExtractedArticle or None
        """
        return self.extract_article(newsletter_content, newsletter_subject)
