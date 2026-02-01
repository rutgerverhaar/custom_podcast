# Newsletter Monitoring Agent

> **Deep dive:** See `.claude/context/architecture.md` for architecture diagrams and trade-offs.
> **Implementation plan:** See `.claude/context/planning.md` for phased implementation details.

## What It Does

Monitors your **Hotmail inbox** for **tech/AI newsletters** using **AI-powered classification** (Gemini 2.0 Flash). Stores newsletter metadata in a **SQLite database** for future processing.

**Current Scope:** Backend only (Python, on-demand CLI)
**Future Scope:** Next.js frontend + FastAPI REST API + real-time monitoring

---

## Pipeline

```
Hotmail Inbox → Microsoft Graph API → AI Agent (Gemini) → Classification → SQLite Storage
```

**Workflow:**
1. Fetch emails since last check (timestamp-based)
2. For each email: Agent classifies as newsletter (YES/NO + confidence + reason)
3. If newsletter: Save to database (sender, subject, date, preview)
4. Update last check timestamp

---

## Project Structure

```
backend/
├── pyproject.toml          # UV dependencies
├── uv.lock                 # Lock file
├── .env                    # Credentials (gitignored)
├── .env.example            # Template
├── README.md               # Setup guide
├── src/
│   ├── main.py             # CLI entry point
│   ├── config/
│   │   └── settings.py     # Pydantic settings
│   ├── email_monitor/
│   │   ├── graph_client.py # Microsoft Graph API client
│   │   ├── agent.py        # Gemini classification agent
│   │   └── processor.py    # Orchestrator
│   └── storage/
│       ├── models.py       # SQLAlchemy models
│       └── repository.py   # Data access layer
└── tests/
```

---

## Core Components

| Component | Purpose | Technology |
|-----------|---------|------------|
| **GraphEmailClient** | Fetch emails from Hotmail | Microsoft Graph API + OAuth2 |
| **NewsletterAgent** | Classify emails as newsletters | Google Gemini 2.0 Flash |
| **NewsletterRepository** | Save/retrieve newsletters | SQLAlchemy + SQLite |
| **EmailProcessor** | Orchestrate workflow | Python async/await |

---

## Configuration

### Environment Variables (.env)

```bash
# Azure App Registration
AZURE_CLIENT_ID=<your-client-id>
AZURE_CLIENT_SECRET=<your-client-secret>
AZURE_TENANT_ID=common
EMAIL_ADDRESS=you@hotmail.com

# Gemini API
GEMINI_API_KEY=<your-gemini-key>

# Database
DATABASE_URL=sqlite:///./newsletter_monitor.db

# Logging
LOG_LEVEL=INFO
```

### Agent Settings

```python
# settings.py
agent_model = "gemini-2.0-flash-exp"
agent_temperature = 0.1  # Low = deterministic
```

---

## Database Schema

### Table: newsletters

```sql
CREATE TABLE newsletters (
    id INTEGER PRIMARY KEY,
    message_id TEXT UNIQUE,        -- Email ID from Graph API
    sender TEXT,                   -- From address
    subject TEXT,                  -- Subject line
    received_date TIMESTAMP,       -- When email was received
    body_preview TEXT,             -- First ~300 chars
    classification_confidence TEXT, -- HIGH/MEDIUM/LOW
    classification_reason TEXT,    -- Agent's reasoning
    created_at TIMESTAMP           -- When saved to DB
);
```

### Table: monitor_state

```sql
CREATE TABLE monitor_state (
    id INTEGER PRIMARY KEY,
    last_check_timestamp TIMESTAMP, -- Last processing time
    updated_at TIMESTAMP
);
```

---

## Usage

### Setup (One-time)

```bash
# Navigate to backend
cd backend

# Install dependencies with UV
uv sync

# Copy environment template
cp .env.example .env

# Edit .env with your credentials
# (Azure client ID/secret + Gemini API key)
```

### Run

```bash
# Process new emails
uv run python -m src.main
```

**Output:**
```
======================================
Newsletter Monitor - Starting
======================================
Testing Microsoft Graph connection...
Successfully connected as: Your Name (you@hotmail.com)
Processing emails...
✓ Newsletter detected (HIGH): This Week in AI - January 2026
✗ Not a newsletter: Re: Meeting tomorrow
======================================
Processing Summary
======================================
Total emails checked: 23
Newsletters identified: 5
Newsletters saved: 5
======================================

Recent Newsletters:
  • [2026-01-31 10:23:00] newsletter@techcrunch.com
    This Week in AI - January 2026
    Confidence: HIGH

  • [2026-01-30 08:15:00] info@thebatch.ai
    The Batch: Weekly AI News
    Confidence: HIGH
...
```

---

## AI Agent Logic

**Prompt Template:**
```
Analyze this email and determine if it's a TECH or AI newsletter.

FROM: {sender}
SUBJECT: {subject}
PREVIEW: {body_preview}

Respond with:
DECISION: [YES or NO]
CONFIDENCE: [HIGH, MEDIUM, or LOW]
REASON: [One sentence explanation]
```

**Example Classification:**
```
Input:
  FROM: newsletter@techcrunch.com
  SUBJECT: This Week in AI - January 2026
  PREVIEW: Here's your weekly roundup of AI news...

Output:
  DECISION: YES
  CONFIDENCE: HIGH
  REASON: Sender is from a known tech publication and subject indicates weekly newsletter format.
```

---

## Dependencies (UV)

**Core:**
- `msal` - Microsoft Authentication Library
- `msgraph-sdk` - Microsoft Graph API client
- `google-generativeai` - Gemini API
- `sqlalchemy` - Database ORM
- `pydantic-settings` - Configuration management
- `loguru` - Logging

**Full list:** See `pyproject.toml`

**Install:**
```bash
uv add <package-name>
```

---

## Key Design Decisions

### Why Microsoft Graph API?
- OAuth2 is the only supported auth method for Hotmail
- Rich API with server-side filtering
- Supports webhooks for future real-time monitoring

### Why Gemini 2.0 Flash?
- **Free tier:** 1,500 requests/day (sufficient for email monitoring)
- **Fast:** ~1-2s per classification
- **Good quality:** Structured output with reasoning
- Easy to swap for Claude/OpenAI later

### Why SQLite?
- **Zero config:** Single file database
- **Lightweight:** Perfect for personal use
- **Production path:** Swap to PostgreSQL with 1-line config change (SQLAlchemy)

### Why UV?
- **Fast:** 10-100x faster than pip
- **Modern:** Lock file for reproducible builds
- **Standard:** Uses `pyproject.toml` (pip-compatible)

---

## Future Enhancements

### Phase 2: FastAPI REST API
```python
GET  /newsletters       # List newsletters
POST /process          # Trigger processing
GET  /stats            # Processing statistics
PUT  /settings         # Update agent config
```

### Phase 3: Next.js Frontend
- Dashboard with newsletter list
- Filters (sender, date range)
- Search functionality
- Agent prompt customization

### Phase 4: Real-time Monitoring
- Graph API webhooks (push notifications)
- Background processing (Celery/RQ)
- Instant newsletter detection

### Phase 5: Advanced Features
- Newsletter summarization (LLM)
- Topic extraction (NLP)
- Duplicate detection (fuzzy matching)
- Multi-account support
- Export to Markdown/PDF

---

## Package Management: UV

**All commands use UV, never pip:**

```bash
# Install dependencies
uv add <package>

# Sync environment
uv sync

# Run Python scripts
uv run python script.py

# Run main application
uv run python -m src.main
```

**Why UV?**
- Faster dependency resolution
- Reproducible builds (`uv.lock`)
- Modern Python tooling
- Compatible with existing `pyproject.toml`

---

## Development Workflow

```bash
# 1. Add dependency
uv add requests

# 2. Run tests
uv run pytest tests/

# 3. Run application
uv run python -m src.main

# 4. Format code (when added)
uv run black src/

# 5. Type checking (when added)
uv run mypy src/
```

---

## Troubleshooting

**Issue:** "Authentication failed"
- **Fix:** Check `AZURE_CLIENT_ID` and `AZURE_CLIENT_SECRET` in `.env`
- Verify API permissions in Azure Portal (Mail.Read, User.Read)

**Issue:** "Gemini API quota exceeded"
- **Fix:** Free tier = 1,500 requests/day
- Upgrade to paid tier or use Claude/OpenAI

**Issue:** "No emails found"
- **Fix:** Check `EMAIL_ADDRESS` matches your Hotmail account
- Verify emails exist after last check timestamp

**Issue:** "Database locked"
- **Fix:** SQLite doesn't support concurrent writes
- Ensure only one instance of the app is running
- Migrate to PostgreSQL for production

---

## Success Criteria

- ✅ Can authenticate with Microsoft Graph
- ✅ Can fetch emails from Hotmail inbox
- ✅ AI agent classifies newsletters with >90% accuracy
- ✅ Newsletters saved to database (no duplicates)
- ✅ Timestamp tracking works (incremental processing)
- ✅ CLI displays clear, actionable output
- ✅ Documentation is complete and beginner-friendly

---

## Links

- **Azure Portal:** https://portal.azure.com
- **Gemini API:** https://aistudio.google.com/apikey
- **UV Documentation:** https://docs.astral.sh/uv/
- **Microsoft Graph Docs:** https://learn.microsoft.com/graph/
