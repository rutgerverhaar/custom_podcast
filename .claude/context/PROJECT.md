# Newsletter Monitoring Agent

AI-powered email monitoring for Gmail that classifies tech/AI newsletters using Gemini 2.0 Flash. Backend-only (Python + UV), architected for future Next.js frontend.

---

## Quick Start

```bash
cd backend
uv sync                           # Install dependencies
cp .env.example .env              # Add Azure + Gemini credentials
uv run python -m src.main         # Process emails
```

**Prerequisites:** Gmail app password (2 min) + Gemini API key (2 min)

---

## Architecture

```
User runs CLI → EmailProcessor
                    ├→ GmailClient (fetch emails via IMAP)
                    ├→ NewsletterAgent (classify with Gemini)
                    └→ Repository (save to SQLite)
```

### Components

| Component | Purpose | Technology |
|-----------|---------|------------|
| `EmailProcessor` | Orchestrate workflow + timestamp tracking | Python async |
| `GmailClient` | Fetch emails since last check | IMAP + App Password |
| `NewsletterAgent` | Classify as newsletter (YES/NO + confidence) | Gemini 2.0 Flash |
| `Repository` | CRUD + duplicate detection | SQLAlchemy + SQLite |

### Data Flow

```
1. Get last_check_timestamp from DB
2. Fetch emails since timestamp via IMAP
3. For each email:
   - Agent classifies (sender + subject + preview)
   - If newsletter: Save to DB
4. Update last_check_timestamp
```

---

## Implementation Plan

### Phase 0: Prerequisites (4 min - manual)
- Enable Gmail 2FA + generate app password
- Gemini API key from aistudio.google.com
- Create `.env` file

### Phase 1: Foundation (15 min)
```bash
uv init
uv add imap-tools google-generativeai sqlalchemy pydantic-settings loguru python-dotenv
```
**Files:** `pyproject.toml`, `src/config/settings.py`, `.env.example`, `README.md`

### Phase 2: Database (20 min)
**Files:** `src/storage/models.py`, `src/storage/repository.py`
**Models:** Newsletter (message_id, sender, subject, date, preview, confidence), MonitorState (timestamp)

### Phase 3: Gmail Client (20 min)
**File:** `src/email_monitor/gmail_client.py`
**Methods:** `get_emails_since(timestamp)`, `test_connection()`

### Phase 4: AI Agent (20 min)
**File:** `src/email_monitor/agent.py`
**Logic:** Prompt → Gemini → Parse response (DECISION/CONFIDENCE/REASON)

### Phase 5: Processor (20 min)
**File:** `src/email_monitor/processor.py`
**Logic:** Fetch → Classify → Save → Update timestamp → Return stats

### Phase 6: CLI (15 min)
**File:** `src/main.py`
**Output:** Connection test → Processing stats → Recent newsletters list

### Phase 7: Documentation (10 min)
**Update:** README with Azure setup, troubleshooting, examples

**Total:** ~2.5 hours

---

## Technical Reference

### Database Schema

```sql
-- newsletters table
message_id TEXT UNIQUE        -- Primary dedupe key
sender TEXT                   -- From address
subject TEXT                  -- Subject line
received_date TIMESTAMP       -- Email timestamp
body_preview TEXT             -- First ~300 chars
classification_confidence TEXT -- HIGH/MEDIUM/LOW
classification_reason TEXT    -- Agent explanation

-- monitor_state table
last_check_timestamp TIMESTAMP -- Incremental processing
```

### Environment Variables

```bash
EMAIL_ADDRESS=you@gmail.com
EMAIL_PASSWORD=xxxx-xxxx-xxxx-xxxx  # 16-char app password
GEMINI_API_KEY=xxx
DATABASE_URL=sqlite:///./newsletter_monitor.db
```

### Agent Prompt

```
Analyze this email and determine if it's a TECH or AI newsletter.

FROM: {sender}
SUBJECT: {subject}
PREVIEW: {preview[:300]}

Respond:
DECISION: [YES or NO]
CONFIDENCE: [HIGH, MEDIUM, or LOW]
REASON: [One sentence]
```

**Temperature:** 0.1 (deterministic)

---

## Key Decisions

| Choice | Why |
|--------|-----|
| **Gmail IMAP** | Simple app password, standard protocol, no OAuth2 complexity |
| **Gemini 2.0 Flash** | Free tier (1.5K/day), fast (~1-2s), structured output |
| **SQLite** | Zero config, production path via SQLAlchemy (1-line swap to PostgreSQL) |
| **UV** | 10-100x faster than pip, lock file, `pyproject.toml` compatible |

---

## Future Phases

- **Phase 8:** FastAPI endpoints (`GET /newsletters`, `POST /process`)
- **Phase 9:** Gmail Push notifications (real-time processing)
- **Phase 10:** Next.js dashboard (filters, search, stats)
- **Phase 11:** Production (PostgreSQL, Docker, secrets management)

---

## Project Structure

```
backend/
├── pyproject.toml              # UV dependencies
├── .env                        # Secrets (gitignored)
├── src/
│   ├── main.py                 # CLI entry
│   ├── config/settings.py      # Pydantic settings
│   ├── email_monitor/
│   │   ├── gmail_client.py     # Gmail IMAP client
│   │   ├── agent.py            # Gemini classifier
│   │   └── processor.py        # Orchestrator
│   └── storage/
│       ├── models.py           # SQLAlchemy models
│       └── repository.py       # Data access
└── tests/
```

---

## Commands

```bash
# Development
uv add <package>                # Add dependency
uv sync                         # Install all deps
uv run python -m src.main       # Run app

# Testing (future)
uv run pytest tests/
uv run python test_storage.py  # Phase-specific tests
```
