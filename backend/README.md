# Newsletter Monitor - Backend

AI-powered Gmail inbox monitoring that identifies tech/AI newsletters using Gemini 2.0 Flash, with personalized article recommendations.

**Current Status:** ✅ Phases 0-8 Complete

---

## Quick Start

```bash
# 1. Install dependencies
uv sync

# 2. Setup credentials
cp .env.example .env
# Edit .env with your credentials (see Prerequisites below)

# 3. Test connection
uv run python -m src.main --dry-run

# 4. Set up preferences (Phase 8)
uv run python -m src.main --onboarding

# 5. Process emails
uv run python -m src.main --max-emails 10
```

---

## Features

### Core System (Phases 0-7)
- ✅ Gmail IMAP integration with app password authentication
- ✅ AI classification using Gemini 2.0 Flash
- ✅ SQLite database with duplicate prevention
- ✅ Incremental processing (tracks last check timestamp)
- ✅ CLI with multiple modes (normal, dry-run, stats)

### Personalization (Phase 8 - Complete)
- ✅ **8A:** User profile with tiered interests (HIGH/MEDIUM/LOW)
- ✅ **8B:** Interactive onboarding CLI for preference setup
- ✅ **8C:** AI-powered article extraction from newsletters
- ✅ **8D:** Semantic matching and relevance scoring
- ✅ **8E:** Article recommendations with star ratings
- ✅ **8F:** Adaptive preference learning from feedback

---

## Prerequisites

### 1. Gmail App Password

**Enable 2FA:**
1. Go to [myaccount.google.com/security](https://myaccount.google.com/security)
2. Enable **2-Step Verification**

**Generate App Password:**
1. Go to [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords)
2. App: **Mail**, Device: **Other (Newsletter Monitor)**
3. Copy the 16-character password (remove spaces)

### 2. Gemini API Key

1. Go to [aistudio.google.com/apikey](https://aistudio.google.com/apikey)
2. Click **Create API Key**
3. Copy the key

**Free Tier:** 1,500 requests/day (use `gemini-1.5-flash` for higher limits with paid tier)

### 3. Environment Setup

```bash
cp .env.example .env
```

Edit `.env`:
```bash
EMAIL_ADDRESS=your-email@gmail.com
EMAIL_PASSWORD=abcdefghijklmnop  # 16-char app password
GEMINI_API_KEY=your-gemini-api-key
DATABASE_URL=sqlite:///./newsletter_monitor.db
LOG_LEVEL=INFO
AGENT_MODEL=gemini-2.0-flash-exp
AGENT_TEMPERATURE=0.1
```

---

## CLI Commands

### Email Processing

```bash
# View all options
uv run python -m src.main --help

# Test connection (no processing)
uv run python -m src.main --dry-run

# View statistics
uv run python -m src.main --stats

# Process emails (default: 1)
uv run python -m src.main

# Process multiple with verbose logging
uv run python -m src.main --max-emails 50 --verbose
```

### Personalization (Phase 8)

```bash
# Set up your preferences (interactive questionnaire)
uv run python -m src.main --onboarding

# Clear all preferences and feedback
uv run python -m src.main --reset-preferences

# Get personalized recommendations
uv run python -m src.main --recommend
uv run python -m src.main --recommend --threshold 70   # Custom threshold (0-100)
uv run python -m src.main --recommend --limit 5        # Limit articles per session

# Preference learning (Phase 8F)
uv run python -m src.main --learn-preferences          # Analyze feedback and suggest changes
uv run python -m src.main --learn-preferences --auto-apply  # Apply without confirmation
```

### Command Options

| Option | Description |
|--------|-------------|
| `--max-emails N` | Maximum emails to process (default: 1) |
| `--dry-run` | Test connection only |
| `--stats` | Show statistics without processing |
| `--verbose` / `-v` | Enable DEBUG logging |
| `--onboarding` | Set up user preferences |
| `--reset-preferences` | Clear all user data |
| `--recommend` | Show personalized recommendations |
| `--threshold N` | Min relevance for recommendations (0-100, default: 50) |
| `--limit N` | Max recommendations per session (default: 10) |
| `--learn-preferences` | Analyze feedback and suggest tier changes |
| `--auto-apply` | Apply preference changes without confirmation |

---

## Project Structure

```
backend/
├── pyproject.toml              # UV dependencies
├── .env                        # Secrets (gitignored)
├── .env.example                # Template
├── src/
│   ├── config/
│   │   └── settings.py         # Pydantic configuration
│   ├── storage/
│   │   ├── models.py           # SQLAlchemy models (6 tables)
│   │   └── repository.py       # Data access layer
│   ├── personalization/        # Phase 8
│   │   ├── __init__.py         # PREDEFINED_TOPICS (12 categories)
│   │   ├── onboarding.py       # Interactive preference setup
│   │   ├── article_extractor.py # Gemini article extraction
│   │   ├── relevance_scorer.py # Weighted relevance scoring (8D)
│   │   ├── recommendations.py  # Article display and ratings (8E)
│   │   └── preference_learner.py # Adaptive tier adjustment (8F)
│   ├── email_monitor/
│   │   ├── gmail_client.py     # Gmail IMAP client
│   │   ├── agent.py            # Newsletter classification
│   │   └── processor.py        # Email processing orchestration
│   └── main.py                 # CLI entry point
├── tests/                      # 146 tests total
│   ├── test_storage.py         # 11 tests
│   ├── test_gmail_client.py    # 6 tests
│   ├── test_agent_unit.py      # 9 tests
│   ├── test_agent.py           # 8 tests
│   ├── test_processor.py       # 7 tests
│   ├── test_cli.py             # 8 tests
│   ├── test_cli_integration.py # 2 tests
│   ├── test_personalization_models.py  # 13 tests (Phase 8A)
│   ├── test_onboarding.py      # 14 tests (Phase 8B)
│   ├── test_article_extractor.py # 18 tests (Phase 8C)
│   ├── test_relevance_scorer.py # 20 tests (Phase 8D)
│   ├── test_relevance_integration.py # 7 tests (Phase 8D)
│   ├── test_recommendations.py # 30 tests (Phase 8E)
│   └── test_preference_learner.py # 30 tests (Phase 8F)
└── examples/
    ├── run_full_workflow.py    # Complete workflow demo
    ├── use_processor.py        # EmailProcessor API demo
    ├── use_relevance_scorer.py # Relevance scoring demo
    └── use_cli.md              # CLI usage guide
```

---

## Database Schema

```sql
-- Core tables
CREATE TABLE newsletters (
    id INTEGER PRIMARY KEY,
    message_id TEXT UNIQUE,
    sender TEXT,
    subject TEXT,
    received_date TIMESTAMP,
    body_preview TEXT,
    classification_confidence TEXT,  -- HIGH/MEDIUM/LOW
    classification_reason TEXT,
    created_at TIMESTAMP
);

CREATE TABLE monitor_state (
    id INTEGER PRIMARY KEY,
    last_check_timestamp TIMESTAMP,
    updated_at TIMESTAMP
);

-- Personalization tables (Phase 8A)
CREATE TABLE user_profile (
    id INTEGER PRIMARY KEY,
    user_id TEXT UNIQUE DEFAULT 'default_user',
    interests JSON,              -- {"high": [...], "medium": [...], "low": [...]}
    onboarding_completed BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP,
    updated_at TIMESTAMP
);

CREATE TABLE articles (
    id INTEGER PRIMARY KEY,
    newsletter_id INTEGER REFERENCES newsletters(id),
    title TEXT NOT NULL,
    summary TEXT,
    url TEXT,
    topics JSON,                 -- ["AI & Machine Learning", "Python"]
    relevance_score FLOAT,       -- 0-100
    created_at TIMESTAMP
);

CREATE TABLE article_feedback (
    id INTEGER PRIMARY KEY,
    user_id TEXT DEFAULT 'default_user',
    article_id INTEGER REFERENCES articles(id) ON DELETE CASCADE,
    rating INTEGER,              -- 1-5 stars, NULL for skipped
    timestamp TIMESTAMP
);
```

---

## Testing

```bash
cd backend

# Run all tests by phase
uv run python -m tests.test_storage           # Phase 2: Database (11 tests)
uv run python -m tests.test_gmail_client      # Phase 3: Gmail (6 tests)
uv run python -m tests.test_agent_unit        # Phase 4: AI Agent unit (9 tests)
uv run python -m tests.test_agent             # Phase 4: AI Agent integration (8 tests)
uv run python -m tests.test_processor         # Phase 5: Processor (7 tests)
uv run python -m tests.test_cli               # Phase 6: CLI (8 tests)
uv run python -m tests.test_cli_integration   # Phase 6: CLI integration (2 tests)

# Phase 8 tests
uv run python -m tests.test_personalization_models  # 8A: Database models (13 tests)
uv run python -m tests.test_onboarding              # 8B: Onboarding CLI (14 tests)
uv run python -m tests.test_article_extractor       # 8C: Article extraction (18 tests)
uv run python -m tests.test_relevance_scorer        # 8D: Relevance scoring (20 tests)
uv run python -m tests.test_relevance_integration   # 8D: Scoring integration (7 tests)
uv run python -m tests.test_recommendations         # 8E: Recommendations (30 tests)
uv run python -m tests.test_preference_learner      # 8F: Preference learning (30 tests)
```

**Total:** 146 tests passing

**Note:** Integration tests (`test_agent.py`, `test_processor.py`) require API quota. Unit tests work offline.

---

## Personalization Guide (Phase 8)

### Setting Up Preferences

Run the onboarding wizard:

```bash
uv run python -m src.main --onboarding
```

**Step 1:** Select topics you're interested in (12 categories available):
```
 1. AI & Machine Learning
 2. Software Development / Programming
 3. Cloud & DevOps (AWS, Azure, GCP)
 4. Cybersecurity
 5. Data Science & Analytics
 6. Startups & Entrepreneurship
 7. Product Management
 8. Web Development (Frontend/Backend)
 9. Mobile Development
10. Blockchain / Web3
11. Hardware / IoT
12. Career / Tech Industry News

Enter numbers (comma-separated): 1,2,5
```

**Step 2:** Assign priority levels:
- **HIGH:** Topics you definitely want to see
- **MEDIUM:** Interesting but not essential
- **LOW:** Might be interesting occasionally

### Resetting Preferences

To start fresh:

```bash
uv run python -m src.main --reset-preferences
```

This clears all user preferences and article feedback.

### Getting Recommendations (Phase 8E)

After processing emails and extracting articles, get personalized recommendations:

```bash
uv run python -m src.main --recommend
```

**Session Flow:**
1. Articles above your relevance threshold are displayed
2. For each article, you can:
   - Rate **1-5 stars** (type the number)
   - **Skip** (press 's' or Enter)
   - **Quit** (press 'q')
3. Session summary shows your rating distribution

**Example Session:**
```
======================================================================
  Article 1 of 3
======================================================================

  GPT-5 Released: What Developers Need to Know

  OpenAI announces GPT-5 with improved reasoning capabilities...

  Link: https://example.com/gpt5-release

  Topics: AI & Machine Learning, Software Development / Programming

  Relevance: 80/100

  Rate this article:
  [1-5] Stars  |  [s] Skip  |  [q] Quit session

  Your rating: 5
  -> Rated: ***** (5/5)
```

**Filtering Options:**
- `--threshold 70` - Only show articles with relevance >= 70
- `--limit 5` - Show max 5 articles per session

### Article Extraction

The `ArticleExtractor` (Phase 8C) uses Gemini to parse newsletters and extract:
- Title
- Summary (2-3 sentences)
- URL (if present)
- Topics (mapped to predefined categories)

**Modes:**
- **Agentic (default):** Trusts AI to return exact category names
- **Defensive:** Applies fuzzy matching rules for older models

### Preference Learning (Phase 8F)

After rating articles, use preference learning to improve recommendations:

```bash
uv run python -m src.main --learn-preferences
```

**How it works (fully deterministic - no AI):**
1. Analyzes your article ratings by topic
2. Suggests tier changes based on patterns:
   - **Promote:** Topics with avg rating >= 4.0 (from 3+ ratings)
   - **Demote:** Topics with avg rating <= 2.0 (from 3+ ratings)
   - **Add:** New topics discovered through high ratings
   - **Remove:** Low-tier topics consistently rated poorly
3. Shows suggestions and asks for confirmation (or use `--auto-apply`)

**Example Session:**
```
======================================================================
  Preference Learning
======================================================================

  Analyzing your feedback to improve recommendations...

  Analyzed 4 topics from your ratings.

  Top topics by rating count:
    - AI & Machine Learning [HIGH]: 4.8/5 (5 ratings)
    - Blockchain / Web3 [LOW]: 1.3/5 (4 ratings)
    - Mobile Development: 4.5/5 (3 ratings)

Suggested preference changes based on your feedback:

PROMOTIONS (topics you consistently liked):
  + AI & Machine Learning: HIGH -> HIGH
    (already at highest tier)

DEMOTIONS (topics you didn't enjoy):
  - Blockchain / Web3: LOW -> REMOVE
    (1.3/5 avg from 4 ratings)

NEW TOPICS (discovered from your high ratings):
  * Mobile Development -> MEDIUM
    (4.5/5 avg from 3 ratings)

  Would you like to apply these changes? [y/N]: y

  Changes applied successfully!
    Promotions: 0
    Demotions: 0
    Additions: 1
    Removals: 1
```

---

## Configuration

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `EMAIL_ADDRESS` | Gmail address | - | Yes |
| `EMAIL_PASSWORD` | Gmail app password | - | Yes |
| `GEMINI_API_KEY` | Gemini API key | - | Yes |
| `DATABASE_URL` | Database connection | `sqlite:///./newsletter_monitor.db` | No |
| `LOG_LEVEL` | Logging level | `INFO` | No |
| `IMAP_SERVER` | IMAP server | `imap.gmail.com` | No |
| `IMAP_PORT` | IMAP port | `993` | No |
| `AGENT_MODEL` | Gemini model | `gemini-2.0-flash-exp` | No |
| `AGENT_TEMPERATURE` | LLM temperature | `0.1` | No |

---

## Troubleshooting

### Connection Issues

**"Settings validation error"**
- Ensure `.env` file exists in `backend/` directory
- Check all required variables are set

**"Failed to connect to Gmail"**
- Verify EMAIL_ADDRESS and EMAIL_PASSWORD
- Must use app password (not regular Gmail password)
- Test with `uv run python -m src.main --dry-run`

**"Module not found"**
- Run `uv sync` to install dependencies
- Ensure you're in `backend/` directory

### API Issues

**"429 Quota exceeded" (Gemini)**
- Free tier: 1,500 requests/day
- Wait for daily reset or upgrade to paid tier
- Reduce `--max-emails` to limit API calls
- Use `gemini-1.5-flash` for higher rate limits

**"Empty or invalid response from Gemini"**
- Verify GEMINI_API_KEY is valid
- Check API quota hasn't been exceeded

### Database Issues

**"Database locked" (Windows)**
- Close all database connections
- Normal when SQLite files are in use

**"Can't compare offset-naive and offset-aware datetimes"**
- Already handled - timestamps auto-converted to naive UTC

### Phase 8 Issues

**"User profile not found" during recommendations**
- Run `--onboarding` first to set up preferences

**Article extraction returns empty topics**
- Fallback topic ("Career / Tech Industry News") is assigned
- Check newsletter content has extractable articles

**Onboarding cancelled unexpectedly**
- Press Ctrl+C at any prompt to cancel gracefully
- Run `--onboarding` again to restart

**"No new recommendations available"**
- Process more emails: `--max-emails 20`
- Lower threshold: `--recommend --threshold 30`
- Check articles exist: `--stats`

**Recommendations show same articles**
- Already-rated articles are excluded automatically
- Use `--reset-preferences` to clear feedback history

**"No changes suggested" during preference learning**
- Need 3+ ratings per topic before changes are suggested
- Ratings between 2.0-4.0 are considered ambiguous (no action)
- Rate more articles to accumulate feedback data

---

## Architecture

```
User CLI → EmailProcessor
              ├→ GmailClient (IMAP)
              ├→ NewsletterAgent (Gemini classification)
              └→ Repository (SQLite)
                    ├→ Newsletter, MonitorState
                    └→ UserProfile, Article, ArticleFeedback

Personalization Flow (Phase 8):
  Onboarding → UserProfile (preferences)
       ↓
  Newsletter → ArticleExtractor (Gemini) → Article (topics)
       ↓
  RelevanceScorer → Article.relevance_score (0-100)
       ↓
  --recommend → Display articles above threshold
       ↓
  User Rating (1-5 stars) → ArticleFeedback
       ↓
  --learn-preferences → PreferenceLearner (deterministic)
       ↓
  Updated UserProfile.interests (tier adjustments)
```

---

## Implementation Roadmap

| Phase | Status | Description |
|-------|--------|-------------|
| 0 | ✅ | Prerequisites (Gmail 2FA, API keys) |
| 1 | ✅ | Foundation (UV, Pydantic, project structure) |
| 2 | ✅ | Database layer (SQLAlchemy, Repository) |
| 3 | ✅ | Gmail IMAP client |
| 4 | ✅ | AI Agent (Gemini classification) |
| 5 | ✅ | Email processor orchestration |
| 6 | ✅ | CLI application |
| 7 | ✅ | Documentation |
| 8A | ✅ | User profile database models |
| 8B | ✅ | Onboarding CLI |
| 8C | ✅ | Article extraction |
| 8D | ✅ | Semantic matching & relevance scoring |
| 8E | ✅ | Recommendation CLI (star ratings, feedback) |
| 8F | ✅ | Preference learning (adaptive tier adjustment) |
| 9 | 📋 | Podcast generation (TTS) |
| 10 | 📋 | FastAPI REST API |
| 11 | 📋 | Real-time monitoring |
| 12 | 📋 | Next.js dashboard |

---

## Development

```bash
# Add dependency
uv add <package>

# Sync environment
uv sync

# Interactive Python
uv run python
>>> from src.config import settings
>>> from src.personalization import PREDEFINED_TOPICS
>>> print(PREDEFINED_TOPICS)
```

---

## Scheduling

### Linux/macOS (Cron)

```bash
# Run every hour
0 * * * * cd /path/to/backend && uv run python -m src.main --max-emails 50
```

### Windows (Task Scheduler)

```
Program: uv
Arguments: run python -m src.main --max-emails 50
Start in: C:\path\to\backend
```

---

## License

MIT
