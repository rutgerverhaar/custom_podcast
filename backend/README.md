# Newsletter Monitor - Backend

AI-powered Gmail inbox monitoring that identifies tech/AI newsletters using Gemini 2.0 Flash.

**Current Status:** 🏗️ In Development - Foundation, Storage & Gmail Client Complete (Phases 0-3)

---

## Quick Start

```bash
# 1. Install dependencies
uv sync

# 2. Setup credentials
cp .env.example .env
# Edit .env with your credentials (see Prerequisites below)

# 3. Run tests
uv run python -m tests.test_storage       # Phase 2: Storage layer
uv run python -m tests.test_gmail_client  # Phase 3: Gmail IMAP
```

**Note:** Email processor and AI agent (Phases 4-7) not yet implemented. Current functionality:
- ✅ Configuration management (Phase 1)
- ✅ Database layer with SQLAlchemy (Phase 2)
- ✅ Newsletter storage and retrieval (Phase 2)
- ✅ Timestamp tracking for incremental processing (Phase 2)
- ✅ Gmail IMAP client with email fetching (Phase 3)
- 🔨 AI classification agent (coming in Phase 4)
- 🔨 Email processor orchestration (coming in Phase 5)

---

## Prerequisites

### 1. Gmail App Password (2 min)

**Enable 2FA:**
1. Go to [myaccount.google.com/security](https://myaccount.google.com/security)
2. Under "Signing in to Google" → Enable **2-Step Verification**

**Generate App Password:**
1. Go to [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords)
2. App: **Mail**, Device: **Other (Newsletter Monitor)**
3. Click **Generate**
4. Copy the 16-character password (remove spaces)

### 2. Gemini API Key (2 min)

1. Go to [aistudio.google.com/apikey](https://aistudio.google.com/apikey)
2. Click **Create API Key**
3. Copy the key

**Free Tier:** 1,500 requests/day

### 3. Environment Setup

```bash
cp .env.example .env
```

Edit `.env`:
```bash
EMAIL_ADDRESS=your-email@gmail.com
EMAIL_PASSWORD=abcdefghijklmnop  # 16-char app password (no spaces)
GEMINI_API_KEY=your-gemini-api-key
DATABASE_URL=sqlite:///./newsletter_monitor.db
LOG_LEVEL=INFO
```

---

## Architecture

**Current Implementation (Phases 0-3):**
```
Settings (Pydantic) ←→ GmailClient (IMAP) ←→ Email
                      ↓
                   Repository (SQLAlchemy) ←→ SQLite Database
```

**Planned Full Architecture:**
```
CLI → EmailProcessor
        ├→ GmailClient (IMAP)      [✅ Complete]
        ├→ NewsletterAgent (Gemini) [Phase 4]
        └→ Repository (SQLite)      [✅ Complete]
```

---

## Project Structure

```
backend/
├── pyproject.toml          # UV dependencies
├── .env                    # Secrets (gitignored)
├── src/
│   ├── config/
│   │   └── settings.py     # ✅ Pydantic configuration
│   ├── storage/
│   │   ├── models.py       # ✅ Newsletter & MonitorState models
│   │   └── repository.py   # ✅ NewsletterRepository
│   └── email_monitor/
│       ├── gmail_client.py # ✅ Gmail IMAP client
│       ├── agent.py        # 🔨 Planned (Phase 4)
│       └── processor.py    # 🔨 Planned (Phase 5)
└── tests/
    ├── test_storage.py     # ✅ 11 passing tests
    └── test_gmail_client.py # ✅ 6 passing tests
```

---

## Current Features (Phases 2-3 Complete)

### 1. Database Layer (Phase 2)

**Models:**
- `Newsletter` - Stores email metadata with duplicate prevention
- `MonitorState` - Tracks last check timestamp for incremental processing

**Repository Methods:**
```python
from sqlalchemy.orm import sessionmaker
from src.storage import init_database, get_engine, NewsletterRepository

# Initialize database
init_database("sqlite:///./newsletter_monitor.db")
engine = get_engine("sqlite:///./newsletter_monitor.db")
Session = sessionmaker(bind=engine)
session = Session()
repo = NewsletterRepository(session)

# Save newsletter
repo.save_newsletter(
    message_id="unique_msg_id",
    sender="newsletter@techcrunch.com",
    subject="This Week in AI",
    received_date=datetime.now(),
    body_preview="AI news this week...",
    classification_confidence="HIGH",
    classification_reason="Known tech publication"
)

# Retrieve newsletters
newsletters = repo.get_all_newsletters(limit=10)
for nl in newsletters:
    print(f"{nl.sender}: {nl.subject}")

# Timestamp tracking
repo.update_last_check_timestamp(datetime.utcnow())
last_check = repo.get_last_check_timestamp()

# Always close session
session.close()
```

### 2. Gmail IMAP Client (Phase 3)

**GmailClient Class:**
```python
from src.config import settings
from src.email_monitor import GmailClient

# Initialize client
client = GmailClient(
    email_address=settings.email_address,
    email_password=settings.email_password
)

# Test connection
connected = client.test_connection()
print(f"Connected: {connected}")

# Fetch recent emails
emails = client.get_emails_since(max_results=10)
for email in emails:
    print(f"{email.sender}: {email.subject}")

# Fetch with timestamp filter
from datetime import datetime, timedelta
week_ago = datetime.now() - timedelta(days=7)
recent = client.get_emails_since(since_timestamp=week_ago, max_results=50)
```

**Email Dataclass:**
```python
@dataclass
class Email:
    message_id: str         # RFC Message-ID or uid-{uid}
    sender: str             # Clean email address (no display name)
    subject: str            # Subject line
    received_date: datetime # Timezone-aware
    body_preview: str       # First 300 chars, HTML decoded
```

**Features:**
- ✅ IMAP connection with app password authentication
- ✅ Server-side date filtering (efficient)
- ✅ RFC Message-ID extraction with UID fallback
- ✅ HTML entity decoding (`&nbsp;` → ` `, etc.)
- ✅ Clean sender extraction (removes display names)
- ✅ Ordered by date DESC (newest first)
- ✅ Graceful error handling

---

**Database Schema:**
```sql
CREATE TABLE newsletters (
    id INTEGER PRIMARY KEY,
    message_id TEXT UNIQUE,          -- Deduplication key
    sender TEXT,                     -- Indexed for filtering
    subject TEXT,
    received_date TIMESTAMP,         -- Indexed for sorting
    body_preview TEXT,
    classification_confidence TEXT,  -- HIGH/MEDIUM/LOW
    classification_reason TEXT,      -- Agent explanation
    created_at TIMESTAMP
);

CREATE TABLE monitor_state (
    id INTEGER PRIMARY KEY,
    last_check_timestamp TIMESTAMP,  -- Incremental processing
    updated_at TIMESTAMP
);
```

---

## Development

```bash
# Add dependency
uv add <package>

# Sync environment
uv sync

# Run storage tests
uv run python -m tests.test_storage

# Interactive Python
uv run python
>>> from src.config import settings
>>> print(settings.database_url)
```

---

## Configuration

All settings loaded from `.env` via Pydantic:

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `EMAIL_ADDRESS` | Gmail address | - | Phase 3+ |
| `EMAIL_PASSWORD` | Gmail app password | - | Phase 3+ |
| `GEMINI_API_KEY` | Gemini API key | - | Phase 4+ |
| `DATABASE_URL` | Database URL | `sqlite:///./newsletter_monitor.db` | Yes |
| `LOG_LEVEL` | Logging level | `INFO` | No |
| `IMAP_SERVER` | IMAP server | `imap.gmail.com` | Phase 3+ |
| `IMAP_PORT` | IMAP port | `993` | Phase 3+ |
| `AGENT_MODEL` | Gemini model | `gemini-2.0-flash-exp` | Phase 4+ |
| `AGENT_TEMPERATURE` | LLM temperature | `0.1` | Phase 4+ |

---

## Testing

**Run storage tests (Phase 2):**
```bash
uv run python -m tests.test_storage
```

**Expected output:**
```
[PASS] All storage tests passed!
- 11/11 tests passing
```

**Run Gmail client tests (Phase 3):**
```bash
uv run python -m tests.test_gmail_client
```

**Expected output:**
```
[PASS] All Gmail client tests passed!
Summary:
  - Connection: Success
  - Total emails fetched: 5
  - Timestamp filter: Working
  - Data structure: Valid
```

**Test coverage:**
- ✅ Storage: 11 tests (CRUD, duplicates, timestamps, queries)
- ✅ Gmail IMAP: 6 integration tests (connection, fetch, filtering, ordering)
- 🔨 AI Agent: Pending (Phase 4)

---

## Troubleshooting

**Issue:** "Settings validation error"
- **Fix:** Ensure `.env` file exists in `backend/` directory
- **Check:** Required variables for current phase (see Configuration table)

**Issue:** "Module not found"
- **Fix:** Run `uv sync` to install dependencies
- **Check:** Ensure you're in `backend/` directory

**Issue:** "Database locked" (Windows)
- **Fix:** Close all database connections before deleting test databases
- **Note:** Normal behavior on Windows when SQLite files are in use

**Issue:** "Can't compare offset-naive and offset-aware datetimes"
- **Fix:** Already handled in Phase 2! Timestamps auto-converted to naive UTC

---

## Implementation Roadmap

### ✅ Phase 0: Prerequisites
- Gmail 2FA + app password
- Gemini API key
- Environment setup

### ✅ Phase 1: Foundation (Complete)
- UV project initialization
- Pydantic settings
- Project structure
- Documentation

### ✅ Phase 2: Database Layer (Complete)
- SQLAlchemy models
- Repository pattern
- Comprehensive tests
- Timezone-safe timestamps

### 🔨 Phase 3: Gmail IMAP Client (Next)
- `src/email_monitor/gmail_client.py`
- IMAP connection via `imap-tools`
- Email fetching with timestamp filtering

### 🔨 Phase 4: AI Agent
- `src/email_monitor/agent.py`
- Gemini integration
- Newsletter classification

### 🔨 Phase 5: Email Processor
- `src/email_monitor/processor.py`
- Workflow orchestration
- Stats tracking

### 🔨 Phase 6: CLI Application
- `src/main.py`
- User-facing entry point
- Logging configuration

### 🔨 Phase 7: Final Documentation
- Complete setup guide
- Troubleshooting
- Examples

---

## Dependencies

```toml
[project]
name = "newsletter-monitor"
version = "0.1.0"
requires-python = ">=3.12"

dependencies = [
    "google-generativeai>=0.8.6",  # Gemini API (Phase 4)
    "imap-tools>=1.11.1",          # Gmail IMAP (Phase 3)
    "loguru>=0.7.3",               # Logging
    "pydantic-settings>=2.12.0",   # Config management
    "python-dotenv>=1.2.1",        # .env loading
    "sqlalchemy>=2.0.46",          # ORM (Phase 2)
]
```

---

## Next Steps

**For Development:**
```
/execute phase=3  # Continue with Gmail IMAP client
```

**For Testing:**
```bash
# Test storage layer
uv run python -m tests.test_storage

# Explore database
uv run python
>>> from src.storage import init_database, get_engine, NewsletterRepository
>>> from sqlalchemy.orm import sessionmaker
>>> # ... experiment with repository ...
```

---

## Contributing

This is a learning project. Future enhancements:
- FastAPI REST endpoints (Phase 8)
- Real-time monitoring via webhooks (Phase 9)
- Next.js dashboard (Phase 10)
- Production deployment (Phase 11)

---

## License

MIT
