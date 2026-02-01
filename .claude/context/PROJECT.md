# Newsletter Monitoring Agent

AI-powered email monitoring for Gmail that classifies tech/AI newsletters using Gemini 2.0 Flash. Backend-only (Python + UV), architected for future Next.js frontend.

**Current Status:** ✅ Phases 0-2 Complete | 🔨 Phase 3-7 In Progress

---

## Quick Start

```bash
cd backend
uv sync                           # Install dependencies
cp .env.example .env              # Add Gmail + Gemini credentials
# Edit .env with your credentials
```

**Note:** Phases 3-7 not yet implemented. Use this for development/testing of storage layer.

---

## Implementation Status

### ✅ Phase 0: Prerequisites (Complete)
- Gmail 2FA + app password setup
- Gemini API key obtained
- `.env` file created

### ✅ Phase 1: Foundation (Complete)
**Implemented:**
- UV project initialized (`pyproject.toml`)
- Dependencies installed: `imap-tools`, `google-generativeai`, `sqlalchemy`, `pydantic-settings`, `loguru`, `python-dotenv`
- Configuration management (`src/config/settings.py`)
- `.env.example` template
- `.gitignore` for Python/secrets
- `README.md` with setup instructions

**Files Created:**
```
backend/
├── pyproject.toml
├── .gitignore
├── .env.example
├── README.md
└── src/config/
    ├── __init__.py
    └── settings.py
```

### ✅ Phase 2: Database Layer (Complete)
**Implemented:**
- SQLAlchemy models (Newsletter, MonitorState)
- Repository pattern with CRUD operations
- Duplicate detection (unique constraint on message_id)
- Timezone-safe timestamp handling
- Comprehensive test suite (11 tests, all passing)

**Files Created:**
```
src/storage/
├── __init__.py
├── models.py           # Newsletter, MonitorState tables
└── repository.py       # NewsletterRepository class

tests/
└── test_storage.py     # 11 test cases
```

**Database Schema:**
```sql
-- newsletters table
id INTEGER PRIMARY KEY
message_id TEXT UNIQUE (indexed)
sender TEXT (indexed)
subject TEXT
received_date TIMESTAMP (indexed)
body_preview TEXT
classification_confidence TEXT  -- HIGH/MEDIUM/LOW
classification_reason TEXT
created_at TIMESTAMP

-- monitor_state table
id INTEGER PRIMARY KEY
last_check_timestamp TIMESTAMP
updated_at TIMESTAMP
```

**Repository Methods:**
- `save_newsletter()` - Save with duplicate detection
- `get_last_check_timestamp()` - Get last processing time
- `update_last_check_timestamp()` - Save timestamp (timezone-safe)
- `get_all_newsletters(limit)` - List newsletters
- `get_newsletters_by_sender(sender)` - Filter by sender
- `count_newsletters()` - Total count

### 🔨 Phase 3: Gmail Client (Pending)
**Planned:**
- `src/email_monitor/gmail_client.py`
- IMAP connection via `imap-tools`
- Methods: `get_emails_since(timestamp)`, `test_connection()`

### 🔨 Phase 4: AI Agent (Pending)
**Planned:**
- `src/email_monitor/agent.py`
- Gemini 2.0 Flash integration
- Newsletter classification logic

### 🔨 Phase 5: Processor (Pending)
**Planned:**
- `src/email_monitor/processor.py`
- Orchestrate: Fetch → Classify → Save → Update timestamp

### 🔨 Phase 6: CLI (Pending)
**Planned:**
- `src/main.py`
- Entry point for manual processing

### 🔨 Phase 7: Documentation (Pending)
**Planned:**
- Enhanced README with complete setup
- Troubleshooting guide

---

## Current Architecture

**Implemented:**
```
Settings (Pydantic) ←→ Repository (SQLAlchemy) ←→ SQLite Database
```

**Full Architecture (when complete):**
```
User runs CLI → EmailProcessor
                    ├→ GmailClient (fetch emails via IMAP)
                    ├→ NewsletterAgent (classify with Gemini)
                    └→ Repository (save to SQLite) ✅
```

---

## Environment Variables

**Currently Used:**
```bash
# Database
DATABASE_URL=sqlite:///./newsletter_monitor.db

# Logging
LOG_LEVEL=INFO

# Future use (Phase 3+)
EMAIL_ADDRESS=you@gmail.com
EMAIL_PASSWORD=xxxx-xxxx-xxxx-xxxx
GEMINI_API_KEY=xxx
IMAP_SERVER=imap.gmail.com
IMAP_PORT=993
AGENT_MODEL=gemini-2.0-flash-exp
AGENT_TEMPERATURE=0.1
```

---

## Testing

**Run storage tests:**
```bash
cd backend
uv run python -m tests.test_storage
```

**Expected output:**
```
Testing storage layer...
1. Testing database initialization...
   [OK] Database tables created
...
11. Testing timestamp update (incremental)...
   [OK] Timestamp updated: 2026-01-31 18:00:00

[PASS] All storage tests passed!
```

**Test coverage:**
- Database initialization ✅
- Save newsletter ✅
- Duplicate detection ✅
- Retrieve newsletters ✅
- Filter by sender ✅
- Timestamp tracking ✅
- All 11 tests passing ✅

---

## Development Commands

```bash
# Install dependencies
uv sync

# Add new dependency
uv add <package>

# Run tests
uv run python -m tests.test_storage

# Check settings load
uv run python -c "from src.config import settings; print(settings.email_address)"

# Interactive Python REPL
uv run python
```

---

## Key Design Decisions

| Choice | Why | Status |
|--------|-----|--------|
| **Gmail IMAP** | Simple app password vs OAuth2 complexity | Planned (Phase 3) |
| **Gemini 2.0 Flash** | Free tier (1.5K/day), fast, structured output | Planned (Phase 4) |
| **SQLite** | Zero config, easy PostgreSQL migration via SQLAlchemy | ✅ Implemented |
| **UV** | 10-100x faster than pip, modern tooling | ✅ Implemented |
| **Repository Pattern** | Clean data access, testable | ✅ Implemented |
| **Timezone-safe timestamps** | Prevents naive/aware datetime comparison errors | ✅ Implemented |

---

## Project Structure (Current)

```
backend/
├── pyproject.toml          # UV dependencies
├── uv.lock                 # Reproducible builds
├── .env                    # Secrets (gitignored)
├── .env.example            # Template
├── .gitignore              # Python/IDE/secrets
├── README.md               # User guide
├── src/
│   ├── __init__.py
│   ├── config/
│   │   ├── __init__.py
│   │   └── settings.py     # ✅ Pydantic settings
│   ├── storage/
│   │   ├── __init__.py
│   │   ├── models.py       # ✅ SQLAlchemy models
│   │   └── repository.py   # ✅ Data access layer
│   └── email_monitor/      # 🔨 Empty (Phase 3-5)
└── tests/
    ├── __init__.py
    └── test_storage.py     # ✅ 11 passing tests
```

---

## Future Phases (Post-Phase 7)

- **Phase 8:** FastAPI REST API (`GET /newsletters`, `POST /process`)
- **Phase 9:** Gmail Push notifications (real-time)
- **Phase 10:** Next.js dashboard
- **Phase 11:** Production (PostgreSQL, Docker, secrets management)

---

## Dependencies

**Installed (Phase 1):**
```toml
[project]
dependencies = [
    "google-generativeai>=0.8.6",  # Gemini API
    "imap-tools>=1.11.1",          # Gmail IMAP
    "loguru>=0.7.3",               # Logging
    "pydantic-settings>=2.12.0",   # Config management
    "python-dotenv>=1.2.1",        # .env loading
    "sqlalchemy>=2.0.46",          # ORM
]
```

---

## Next Steps

**To continue development:**
```
/execute phase=3  # Implement Gmail IMAP client
```

**To test current implementation:**
```bash
cd backend
uv run python -m tests.test_storage
```
