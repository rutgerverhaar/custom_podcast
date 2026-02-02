"""Unit tests for Phase 8C: Article extraction.

Tests article extraction, topic matching, and Gemini integration.
"""

from unittest.mock import Mock, patch, MagicMock
from src.personalization.article_extractor import ArticleExtractor, ExtractedArticle
from src.personalization import PREDEFINED_TOPICS


def test_topic_matching_exact():
    """Test exact topic matching (used when use_fuzzy_matching=True).
    
    This tests the _match_topics_to_predefined method which is only 
    called when fuzzy matching is enabled (defensive mode).
    """
    extractor = ArticleExtractor(api_key="fake-key")
    
    topics = ["AI & Machine Learning", "Cloud & DevOps (AWS, Azure, GCP)"]
    matched = extractor._match_topics_to_predefined(topics)
    
    assert matched == topics
    print("[PASS] Exact topic matching works")


def test_topic_matching_fuzzy():
    """Test fuzzy topic matching (used when use_fuzzy_matching=True).
    
    This tests the _match_topics_to_predefined method which is only 
    called when fuzzy matching is enabled (defensive mode).
    """
    extractor = ArticleExtractor(api_key="fake-key")
    
    # Test various fuzzy matches
    test_cases = [
        (["Machine Learning", "LLM"], ["AI & Machine Learning"]),
        (["AWS", "Azure"], ["Cloud & DevOps (AWS, Azure, GCP)"]),
        (["Programming", "Coding"], ["Software Development / Programming"]),
        (["Frontend", "React"], ["Web Development (Frontend/Backend)"]),
        (["Cyber Security"], ["Cybersecurity"]),
        (["Data Analytics"], ["Data Science & Analytics"]),
        (["iOS Development"], ["Mobile Development"]),
        (["Cryptocurrency", "Web3"], ["Blockchain / Web3"]),
        (["Startup Ideas"], ["Startups & Entrepreneurship"]),
        (["Product Manager"], ["Product Management"]),
        (["IoT Devices"], ["Hardware / IoT"]),
        (["Career Advice"], ["Career / Tech Industry News"]),
    ]
    
    for input_topics, expected in test_cases:
        matched = extractor._match_topics_to_predefined(input_topics)
        assert expected[0] in matched, f"Expected {expected[0]} in {matched} for input {input_topics}"
    
    print("[PASS] Fuzzy topic matching works")


def test_topic_matching_mixed():
    """Test mixed predefined and custom topics."""
    extractor = ArticleExtractor(api_key="fake-key")
    
    topics = ["AI & Machine Learning", "Custom Topic", "Python"]
    matched = extractor._match_topics_to_predefined(topics)
    
    assert "AI & Machine Learning" in matched
    assert "Custom Topic" in matched
    assert "Python" in matched
    print("[PASS] Mixed topic matching works")


def test_topic_matching_deduplication():
    """Test that duplicate topics are removed."""
    extractor = ArticleExtractor(api_key="fake-key")
    
    topics = ["Machine Learning", "AI", "LLMs", "GPT"]
    matched = extractor._match_topics_to_predefined(topics)
    
    # All should map to "AI & Machine Learning"
    assert matched.count("AI & Machine Learning") == 1
    print("[PASS] Topic deduplication works")


def test_clean_json_response_plain():
    """Test JSON cleaning with plain JSON response."""
    extractor = ArticleExtractor(api_key="fake-key")
    
    response = '{"title": "Test", "topics": ["AI"]}'
    cleaned = extractor._clean_json_response(response)
    
    assert cleaned == response
    print("[PASS] Plain JSON cleaning works")


def test_clean_json_response_markdown():
    """Test JSON cleaning with markdown code blocks."""
    extractor = ArticleExtractor(api_key="fake-key")
    
    response = '```json\n{"title": "Test", "topics": ["AI"]}\n```'
    cleaned = extractor._clean_json_response(response)
    
    assert "```" not in cleaned
    assert '{"title": "Test"' in cleaned
    print("[PASS] Markdown JSON cleaning works")


def test_clean_json_response_with_text():
    """Test JSON cleaning with surrounding text."""
    extractor = ArticleExtractor(api_key="fake-key")
    
    response = 'Here is the JSON:\n{"title": "Test", "topics": ["AI"]}\nEnd of response'
    cleaned = extractor._clean_json_response(response)
    
    assert cleaned.startswith("{")
    assert cleaned.endswith("}")
    print("[PASS] JSON extraction from text works")


def test_extract_article_success():
    """Test successful article extraction (agentic mode - default)."""
    # Mock Gemini API
    with patch("google.generativeai.configure"):
        with patch("google.generativeai.GenerativeModel") as MockModel:
            mock_model = Mock()
            mock_response = Mock()
            mock_response.text = '''
            {
                "title": "GPT-5 Released",
                "summary": "OpenAI announces GPT-5 with major improvements.",
                "url": "https://example.com/gpt5",
                "topics": ["AI", "Machine Learning"]
            }
            '''
            mock_model.generate_content.return_value = mock_response
            MockModel.return_value = mock_model
            
            # Test agentic mode (default - trust AI)
            extractor = ArticleExtractor(api_key="test-key", use_fuzzy_matching=False)
            article = extractor.extract_article(
                content="GPT-5 has been released...",
                subject="AI News"
            )
            
            assert article is not None
            assert article.title == "GPT-5 Released"
            assert "example.com/gpt5" in article.url
            # In agentic mode, topics are used as-is from Gemini
            assert "AI" in article.topics
            assert "Machine Learning" in article.topics
            print("[PASS] Successful article extraction works (agentic mode)")


def test_extract_article_success_with_fuzzy_matching():
    """Test successful article extraction with fuzzy matching (defensive mode)."""
    # Mock Gemini API
    with patch("google.generativeai.configure"):
        with patch("google.generativeai.GenerativeModel") as MockModel:
            mock_model = Mock()
            mock_response = Mock()
            mock_response.text = '''
            {
                "title": "GPT-5 Released",
                "summary": "OpenAI announces GPT-5 with major improvements.",
                "url": "https://example.com/gpt5",
                "topics": ["AI", "Machine Learning"]
            }
            '''
            mock_model.generate_content.return_value = mock_response
            MockModel.return_value = mock_model
            
            # Test with fuzzy matching enabled
            extractor = ArticleExtractor(api_key="test-key", use_fuzzy_matching=True)
            article = extractor.extract_article(
                content="GPT-5 has been released...",
                subject="AI News"
            )
            
            assert article is not None
            assert article.title == "GPT-5 Released"
            assert "example.com/gpt5" in article.url
            # With fuzzy matching, "AI" and "Machine Learning" → "AI & Machine Learning"
            assert "AI & Machine Learning" in article.topics
            print("[PASS] Successful article extraction works (fuzzy matching mode)")


def test_extract_article_missing_url():
    """Test article extraction without URL."""
    with patch("google.generativeai.configure"):
        with patch("google.generativeai.GenerativeModel") as MockModel:
            mock_model = Mock()
            mock_response = Mock()
            mock_response.text = '''
            {
                "title": "Tech News",
                "summary": "Latest tech updates",
                "url": null,
                "topics": ["Technology"]
            }
            '''
            mock_model.generate_content.return_value = mock_response
            MockModel.return_value = mock_model
            
            extractor = ArticleExtractor(api_key="test-key")
            article = extractor.extract_article(
                content="Tech news content...",
                subject="Weekly Update"
            )
            
            assert article is not None
            assert article.url is None
            assert len(article.topics) > 0
            print("[PASS] Article extraction without URL works")


def test_extract_article_invalid_json():
    """Test handling of invalid JSON response."""
    with patch("google.generativeai.configure"):
        with patch("google.generativeai.GenerativeModel") as MockModel:
            mock_model = Mock()
            mock_response = Mock()
            mock_response.text = "This is not valid JSON"
            mock_model.generate_content.return_value = mock_response
            MockModel.return_value = mock_model
            
            extractor = ArticleExtractor(api_key="test-key")
            article = extractor.extract_article(
                content="Content...",
                subject="Subject"
            )
            
            assert article is None
            print("[PASS] Invalid JSON handling works")


def test_extract_article_missing_required_fields():
    """Test handling of missing required fields."""
    with patch("google.generativeai.configure"):
        with patch("google.generativeai.GenerativeModel") as MockModel:
            mock_model = Mock()
            mock_response = Mock()
            mock_response.text = '''
            {
                "summary": "Only summary provided"
            }
            '''
            mock_model.generate_content.return_value = mock_response
            MockModel.return_value = mock_model
            
            extractor = ArticleExtractor(api_key="test-key")
            article = extractor.extract_article(
                content="Content...",
                subject="Subject"
            )
            
            assert article is None
            print("[PASS] Missing required fields handling works")


def test_extract_article_empty_topics():
    """Test handling of empty topics list."""
    with patch("google.generativeai.configure"):
        with patch("google.generativeai.GenerativeModel") as MockModel:
            mock_model = Mock()
            mock_response = Mock()
            mock_response.text = '''
            {
                "title": "Article",
                "summary": "Description",
                "url": null,
                "topics": []
            }
            '''
            mock_model.generate_content.return_value = mock_response
            MockModel.return_value = mock_model
            
            extractor = ArticleExtractor(api_key="test-key")
            article = extractor.extract_article(
                content="Content...",
                subject="Subject"
            )
            
            assert article is not None
            # Should have fallback topic
            assert len(article.topics) > 0
            assert "Career / Tech Industry News" in article.topics
            print("[PASS] Empty topics fallback works")


def test_build_extraction_prompt():
    """Test extraction prompt construction."""
    extractor = ArticleExtractor(api_key="fake-key")
    
    prompt = extractor._build_extraction_prompt(
        content="Newsletter content here...",
        subject="Weekly Update"
    )
    
    assert "Newsletter Subject: Weekly Update" in prompt
    assert "Newsletter content here..." in prompt
    assert "AI & Machine Learning" in prompt  # Predefined topics included
    assert "JSON" in prompt
    print("[PASS] Prompt construction works")


def test_extract_from_newsletter_wrapper():
    """Test convenience wrapper method."""
    with patch("google.generativeai.configure"):
        with patch("google.generativeai.GenerativeModel") as MockModel:
            mock_model = Mock()
            mock_response = Mock()
            mock_response.text = '''
            {
                "title": "Test Article",
                "summary": "Test summary",
                "url": null,
                "topics": ["AI"]
            }
            '''
            mock_model.generate_content.return_value = mock_response
            MockModel.return_value = mock_model
            
            extractor = ArticleExtractor(api_key="test-key")
            article = extractor.extract_from_newsletter(
                newsletter_content="Content...",
                newsletter_subject="Subject"
            )
            
            assert article is not None
            assert article.title == "Test Article"
            print("[PASS] Convenience wrapper works")


def test_prompt_differs_by_mode():
    """Test that prompt changes based on use_fuzzy_matching flag."""
    extractor_agentic = ArticleExtractor(api_key="fake-key", use_fuzzy_matching=False)
    extractor_fuzzy = ArticleExtractor(api_key="fake-key", use_fuzzy_matching=True)
    
    prompt_agentic = extractor_agentic._build_extraction_prompt("content", "subject")
    prompt_fuzzy = extractor_fuzzy._build_extraction_prompt("content", "subject")
    
    # Agentic mode has STRICT instructions
    assert "IMPORTANT: Use ONLY" in prompt_agentic
    assert "exact predefined categories" in prompt_agentic
    
    # Fuzzy mode allows variations
    assert "You may use variations" in prompt_fuzzy
    assert "they will be normalized" in prompt_fuzzy
    
    print("[PASS] Prompts differ by mode")


def test_clean_json_nested():
    """Test JSON cleaning with nested objects."""
    extractor = ArticleExtractor(api_key="fake-key")
    
    # Nested JSON should be extracted completely
    response = '{"title": "Test", "metadata": {"author": "John", "date": "2026-01-01"}}'
    cleaned = extractor._clean_json_response(response)
    
    assert cleaned == response
    assert cleaned.count('{') == 2
    assert cleaned.count('}') == 2
    print("[PASS] Nested JSON cleaning works")


def test_extract_article_empty_content():
    """Test extraction with empty content."""
    with patch("google.generativeai.configure"):
        with patch("google.generativeai.GenerativeModel") as MockModel:
            mock_model = Mock()
            mock_response = Mock()
            mock_response.text = '{"title": "From Subject", "summary": "No content", "url": null, "topics": ["General"]}'
            mock_model.generate_content.return_value = mock_response
            MockModel.return_value = mock_model
            
            extractor = ArticleExtractor(api_key="test-key")
            article = extractor.extract_article(content="", subject="Test Subject")
            
            assert article is not None
            assert article.title == "From Subject"
            print("[PASS] Empty content handled")


def run_all_tests():
    """Run all Phase 8C tests."""
    print("\n" + "=" * 60)
    print("Phase 8C: Article Extraction Tests")
    print("=" * 60 + "\n")
    
    tests = [
        test_topic_matching_exact,
        test_topic_matching_fuzzy,
        test_topic_matching_mixed,
        test_topic_matching_deduplication,
        test_clean_json_response_plain,
        test_clean_json_response_markdown,
        test_clean_json_response_with_text,
        test_clean_json_nested,
        test_extract_article_success,
        test_extract_article_success_with_fuzzy_matching,
        test_extract_article_missing_url,
        test_extract_article_invalid_json,
        test_extract_article_missing_required_fields,
        test_extract_article_empty_topics,
        test_extract_article_empty_content,
        test_build_extraction_prompt,
        test_prompt_differs_by_mode,
        test_extract_from_newsletter_wrapper,
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            test()
            passed += 1
        except Exception as e:
            print(f"[FAIL] {test.__name__}: {e}")
            import traceback
            traceback.print_exc()
            failed += 1
    
    print("\n" + "=" * 60)
    print(f"Results: {passed} passed, {failed} failed")
    print("=" * 60)
    
    if failed == 0:
        print("\n[SUCCESS] All Phase 8C tests passed!")
        return 0
    else:
        print(f"\n[ERROR] {failed} test(s) failed")
        return 1


if __name__ == "__main__":
    import sys
    sys.exit(run_all_tests())
