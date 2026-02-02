# Newsletter Monitoring Agent

AI-powered Gmail monitoring that classifies tech newsletters using Gemini, with personalized article recommendations.

**Status:** ✅ Phases 0-8 Complete

---

## Quick Start

```bash
cd backend
uv sync
cp .env.example .env    # Add credentials
uv run python -m src.main --onboarding  # Set up preferences
uv run python -m src.main --max-emails 5
```

---

## Implementation Status

| Phase | Status | Description | Tests |
|-------|--------|-------------|-------|
| 0-6 | ✅ | Core system (Gmail, Gemini, SQLite, CLI) | 51 |
| 7 | ✅ | Documentation | - |
| 8A | ✅ | Database models (UserProfile, Article, ArticleFeedback) | 13 |
| 8B | ✅ | User onboarding CLI | 14 |
| 8C | ✅ | Article extraction (Gemini-powered) | 18 |
| 8D | ✅ | Relevance scoring (case-insensitive matching) | 27 |
| 8E | ✅ | Recommendation CLI (star ratings, feedback) | 30 |
| 8F | ✅ | Preference learning (adaptive weights) | 30 |

**Total Tests:** 146 passing

---

## Architecture

```
CLI (main.py)
 ├→ EmailProcessor
 │    ├→ GmailClient (IMAP)
 │    ├→ NewsletterAgent (Gemini classification)
 │    └→ Repository (SQLite)
 │         ├→ Newsletter, MonitorState
 │         └→ UserProfile, Article, ArticleFeedback
 │
 ├→ Onboarding (preference questionnaire)
 ├→ ArticleExtractor (Gemini topic extraction)
 ├→ RelevanceScorer (weighted matching)
 └→ PreferenceLearner (adaptive tier adjustment)
```

---

## Database Schema

```sql
-- Core (Phase 2)
newsletters: id, message_id (unique), sender, subject, received_date, body_preview, classification_*
monitor_state: id, last_check_timestamp, updated_at

-- Personalization (Phase 8A)
user_profile: id, user_id (unique), interests (JSON), onboarding_completed
articles: id, newsletter_id (FK), title, summary, url, topics (JSON), relevance_score
article_feedback: id, user_id, article_id (FK), rating (1-5 or NULL)
```

---

## Project Structure

```
backend/src/
├── config/settings.py           # Pydantic settings
├── storage/
│   ├── models.py                # 6 SQLAlchemy models
│   └── repository.py            # Data access layer
├── email_monitor/
│   ├── gmail_client.py          # IMAP client
│   ├── agent.py                 # Newsletter classification
│   └── processor.py             # Orchestration
├── personalization/
│   ├── __init__.py              # PREDEFINED_TOPICS (12 categories)
│   ├── onboarding.py            # Interactive preference setup
│   ├── article_extractor.py     # Gemini article extraction
│   ├── relevance_scorer.py      # Weighted relevance scoring
│   ├── recommendations.py       # Article display and ratings (8E)
│   └── preference_learner.py    # Adaptive tier adjustment (8F)
└── main.py                      # CLI entry point
```

---

## CLI Commands

```bash
# Email processing
uv run python -m src.main                     # Process emails
uv run python -m src.main --max-emails 10     # Process multiple
uv run python -m src.main --dry-run           # Test connection
uv run python -m src.main --stats             # View statistics

# Personalization
uv run python -m src.main --onboarding        # Set up preferences
uv run python -m src.main --reset-preferences # Clear all data

# Recommendations (Phase 8E)
uv run python -m src.main --recommend                  # View recommendations
uv run python -m src.main --recommend --threshold 70   # Custom threshold
uv run python -m src.main --recommend --limit 5        # Limit articles

# Preference Learning (Phase 8F)
uv run python -m src.main --learn-preferences          # Analyze and suggest changes
uv run python -m src.main --learn-preferences --auto-apply  # Apply without confirmation
```

---

## Environment Variables

```bash
# Required
EMAIL_ADDRESS=you@gmail.com
EMAIL_PASSWORD=xxxx-xxxx-xxxx-xxxx  # Gmail app password
GEMINI_API_KEY=xxx

# Optional
DATABASE_URL=sqlite:///./newsletter_monitor.db
AGENT_MODEL=gemini-2.0-flash-exp
AGENT_TEMPERATURE=0.1
LOG_LEVEL=INFO
```

---

## Testing

```bash
cd backend

# Run all tests
uv run python -m pytest tests/ -v

# Run specific phase
uv run python -m pytest tests/test_relevance_scorer.py tests/test_relevance_integration.py -v  # Phase 8D
uv run python -m pytest tests/test_preference_learner.py -v  # Phase 8F
```

---

## Phase 8 Implementation Details

### 8A: Database Models
- **UserProfile:** Tiered interests as JSON `{"high": [], "medium": [], "low": []}`
- **Article:** Topics as JSON, relevance_score 0-100
- **ArticleFeedback:** Rating 1-5 (NULL = skipped), CASCADE delete

### 8B: User Onboarding
- Interactive CLI: Select from 12 predefined topics
- Assign to HIGH/MEDIUM/LOW priority tiers
- Input validation, graceful cancellation

### 8C: Article Extraction
- **Agentic mode (default):** Trust Gemini output directly
- **Defensive mode:** Optional fuzzy matching (12 rules)
- Retry logic with exponential backoff

### 8D: Relevance Scoring
- **Weights:** HIGH=50, MEDIUM=30, LOW=15 points per topic match
- **Case-insensitive:** `"ai & machine learning"` matches `"AI & Machine Learning"`
- **Deduplication:** Each unique topic counts once
- **Capped at 100:** Maximum relevance score

### 8E: Recommendation CLI
- **Interactive display:** Article title, summary, URL, topics, relevance score
- **Rating input:** 1-5 stars, 's' to skip, 'q' to quit session
- **Feedback storage:** Saved to ArticleFeedback table with user_id
- **Session summary:** Stats with rating distribution, quality feedback
- **Filters:** `--threshold` for minimum relevance, `--limit` for max articles

### 8F: Preference Learning
- **Fully deterministic:** No AI/LLM calls, pure numerical analysis
- **Promotion rules:** Avg rating >= 4.0 with 3+ ratings -> promote to higher tier
- **Demotion rules:** Avg rating <= 2.0 with 3+ ratings -> demote to lower tier
- **New topics:** Discovered topics with high ratings -> add as medium tier
- **Removals:** Low tier topics with very low ratings -> suggest removal

---

## Key Design Decisions

| Choice | Rationale |
|--------|-----------|
| Gmail IMAP | Simple app password vs OAuth2 complexity |
| Gemini Flash | Free tier, fast, structured output |
| SQLite + SQLAlchemy | Zero config, easy PostgreSQL migration |
| UV | 10-100x faster than pip |
| Agentic AI | Trust modern models, minimize hardcoded rules |
| Case-insensitive matching | Robust against LLM output variations |

---

## Future Phases

| Phase | Feature |
|-------|---------|
| 9 | Podcast generation (TTS from high-rated articles) |
| 10 | FastAPI REST API |
| 11 | Real-time Gmail push notifications |
| 12 | Next.js dashboard |
