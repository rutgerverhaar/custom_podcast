# Newsletter Monitoring Agent

AI-powered Gmail monitoring that classifies tech newsletters using Gemini. Python + UV backend, designed for future Next.js frontend.

**Status:** ✅ Phases 0-7 Complete | 🔨 Phase 8 In Progress (8A-8C Done)

---

## Quick Start

```bash
cd backend
uv sync                           # Install dependencies
cp .env.example .env              # Configure credentials
uv run python -m src.main --help  # View options
```

---

## Implementation Status

### ✅ Phases 0-6: Core System (Complete)

| Phase | Description | Key Files | Tests |
|-------|-------------|-----------|-------|
| 0 | Prerequisites | Gmail 2FA, Gemini API key, `.env` | - |
| 1 | Foundation | `src/config/settings.py`, `pyproject.toml` | - |
| 2 | Database | `src/storage/models.py`, `repository.py` | 11 |
| 3 | Gmail Client | `src/email_monitor/gmail_client.py` | 6 |
| 4 | AI Agent | `src/email_monitor/agent.py` | 17 |
| 5 | Processor | `src/email_monitor/processor.py` | 7 |
| 6 | CLI | `src/main.py` | 10 |

### ✅ Phase 7: Documentation (Complete)

**Goal:** Enhanced README with complete setup guide and troubleshooting

**Tasks:**
- [x] Update `backend/README.md` with full setup instructions
- [x] Add troubleshooting guide (common errors, solutions)
- [x] Document all CLI flags and usage examples
- [x] Add Phase 8 personalization documentation

### 🔨 Phase 8: Personalization (In Progress)

**Goal:** Personalized article recommendations with adaptive learning

| Subphase | Status | Description | Tests |
|----------|--------|-------------|-------|
| 8A | ✅ | Database models (UserProfile, Article, ArticleFeedback) | 13 |
| 8B | ✅ | User onboarding CLI (`--onboarding`, `--reset-preferences`) | 14 |
| 8C | ✅ | Article extraction (Gemini-powered, agentic mode) | 18 |
| 8D | 📋 | Semantic matching (weighted relevance scoring) | - |
| 8E | 📋 | Recommendation CLI (star ratings, feedback) | - |
| 8F | 📋 | Preference learning (adaptive weight adjustment) | - |

**Phase 8 Key Features:**
- 12 predefined topic categories with tiered interests (HIGH/MEDIUM/LOW)
- Agentic AI extraction (trusts Gemini) with optional fuzzy matching fallback
- 1-5 star rating system with skip behavior tracking
- Gradual preference learning with conflict detection

---

## Architecture

```
User CLI → EmailProcessor
              ├→ GmailClient (IMAP)
              ├→ NewsletterAgent (Gemini classification)
              └→ Repository (SQLite)
                    ├→ Newsletter, MonitorState
                    └→ UserProfile, Article, ArticleFeedback (Phase 8)
```

---

## Database Schema

```sql
-- Core tables (Phase 2)
newsletters: id, message_id (unique), sender, subject, received_date, body_preview, classification_*
monitor_state: id, last_check_timestamp, updated_at

-- Personalization tables (Phase 8A)
user_profile: id, user_id (unique), interests (JSON), onboarding_completed, created_at
articles: id, newsletter_id (FK), title, summary, url, topics (JSON), relevance_score
article_feedback: id, user_id, article_id (FK), rating (1-5 or NULL), timestamp
```

---

## CLI Commands

```bash
# Email processing
uv run python -m src.main                    # Process emails (default: 1)
uv run python -m src.main --max-emails 10    # Process multiple
uv run python -m src.main --dry-run          # Test connection only
uv run python -m src.main --stats            # View statistics

# Personalization (Phase 8)
uv run python -m src.main --onboarding       # Set up preferences
uv run python -m src.main --reset-preferences # Clear all data
uv run python -m src.main --recommend        # (8E) Show recommendations
uv run python -m src.main --recommend --threshold 70  # (8E) Custom threshold
```

---

## Testing

```bash
cd backend

# Core tests
uv run python -m tests.test_storage           # Phase 2 (11 tests)
uv run python -m tests.test_gmail_client      # Phase 3 (6 tests)
uv run python -m tests.test_agent_unit        # Phase 4 (9 unit tests)
uv run python -m tests.test_agent             # Phase 4 (8 integration tests)
uv run python -m tests.test_processor         # Phase 5 (7 tests)
uv run python -m tests.test_cli               # Phase 6 (8 tests)
uv run python -m tests.test_cli_integration   # Phase 6 (2 tests)

# Personalization tests
uv run python -m tests.test_personalization_models  # Phase 8A (13 tests)
uv run python -m tests.test_onboarding              # Phase 8B (14 tests)
uv run python -m tests.test_article_extractor       # Phase 8C (18 tests)
```

**Total:** 96 tests passing

---

## Environment Variables

```bash
# Required
EMAIL_ADDRESS=you@gmail.com
EMAIL_PASSWORD=xxxx-xxxx-xxxx-xxxx  # Gmail app password
GEMINI_API_KEY=xxx

# Optional (defaults shown)
DATABASE_URL=sqlite:///./newsletter_monitor.db
IMAP_SERVER=imap.gmail.com
IMAP_PORT=993
LOG_LEVEL=INFO
AGENT_MODEL=gemini-2.0-flash-exp
AGENT_TEMPERATURE=0.1
```

---

## Project Structure

```
backend/
├── src/
│   ├── config/settings.py          # Pydantic settings
│   ├── storage/
│   │   ├── models.py               # SQLAlchemy models (6 tables)
│   │   └── repository.py           # Data access layer
│   ├── personalization/            # Phase 8
│   │   ├── __init__.py             # PREDEFINED_TOPICS
│   │   ├── onboarding.py           # Interactive preference setup
│   │   └── article_extractor.py    # Gemini article extraction
│   ├── email_monitor/
│   │   ├── gmail_client.py         # IMAP client
│   │   ├── agent.py                # Newsletter classification
│   │   └── processor.py            # Orchestration
│   └── main.py                     # CLI entry point
├── tests/                          # 10 test files, 96 tests
└── examples/                       # Demo scripts
```

---

## Phase 8 Implementation Details

### 8A: Database Models

- **UserProfile:** Stores tiered interests as JSON `{"high": [...], "medium": [...], "low": [...]}`
- **Article:** Links to Newsletter, stores extracted topics as JSON, relevance_score 0-100
- **ArticleFeedback:** Rating 1-5 (NULL = skipped), CASCADE delete on article removal

### 8B: User Onboarding

- Interactive CLI: Select topics → Assign to HIGH/MEDIUM/LOW tiers
- Input validation: comma-separated numbers, range checks, duplicate prevention
- Graceful cancellation (Ctrl+C), efficient single-write profile creation

### 8C: Article Extraction

- **Agentic mode (default):** Trust Gemini to return exact predefined categories
- **Defensive mode:** Optional fuzzy matching with 12 normalization rules
- JSON cleaning handles markdown, nested objects, malformed responses
- Retry logic with exponential backoff for rate limits

### 8D-8F: Planned

- **8D:** Relevance scoring with weighted topics (HIGH=1.0, MEDIUM=0.5, LOW=0.2)
- **8E:** Article display with star rating input, session summaries
- **8F:** Gradual weight adjustment based on feedback, conflict detection

---

## Key Design Decisions

| Choice | Rationale |
|--------|-----------|
| Gmail IMAP | Simple app password vs OAuth2 complexity |
| Gemini 2.0 Flash | Free tier, fast, structured output |
| SQLite | Zero config, SQLAlchemy enables easy PostgreSQL migration |
| UV | 10-100x faster than pip |
| Repository pattern | Clean data access, testable |
| Agentic AI mode | Trust modern models, reduce hardcoded rules |

---

## Future Phases

| Phase | Feature |
|-------|---------|
| 9 | Podcast generation (TTS from 5-star articles) |
| 10 | FastAPI REST API |
| 11 | Real-time Gmail push notifications |
| 12 | Next.js dashboard |
| 13 | Production (PostgreSQL, Docker) |
