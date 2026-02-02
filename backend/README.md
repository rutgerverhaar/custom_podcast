# Newsletter Monitor - Backend

AI-powered Gmail inbox monitoring that identifies tech/AI newsletters using Gemini 2.0 Flash.

**Current Status:** ✅ CLI Application Ready (Phases 0-6 Complete)

---

## Quick Start

```bash
# 1. Install dependencies
uv sync

# 2. Setup credentials
cp .env.example .env
# Edit .env with your credentials (see Prerequisites below)

# 3. Test the CLI
uv run python -m src.main --dry-run       # Test connection
uv run python -m src.main --stats         # View current statistics

# 4. Process emails
uv run python -m src.main                 # Process up to 50 emails
uv run python -m src.main --max-emails 100 --verbose  # Process 100 with debug logs
```

**Current functionality:**
- ✅ Configuration management (Phase 1)
- ✅ Database layer with SQLAlchemy (Phase 2)
- ✅ Newsletter storage and retrieval (Phase 2)
- ✅ Timestamp tracking for incremental processing (Phase 2)
- ✅ Gmail IMAP client with email fetching (Phase 3)
- ✅ AI classification agent with Gemini 2.0 Flash (Phase 4)
- ✅ Email processor orchestration (Phase 5)
- ✅ CLI application with multiple modes (Phase 6)
- 🔨 Final documentation (coming in Phase 7)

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

**Current Implementation (Phases 0-4):**
```
Settings (Pydantic) ←→ GmailClient (IMAP) ←→ Email
                                              ↓
                        NewsletterAgent (Gemini) ←→ ClassificationResult
                                              ↓
                        Repository (SQLAlchemy) ←→ SQLite Database
```

**Full Architecture (Complete):**
```
CLI [✅ Complete] → EmailProcessor [✅ Complete]
                        ├→ GmailClient (IMAP)       [✅ Complete]
                        ├→ NewsletterAgent (Gemini) [✅ Complete]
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
│   ├── email_monitor/
│   │   ├── gmail_client.py # ✅ Gmail IMAP client
│   │   ├── agent.py        # ✅ NewsletterAgent (Phase 4)
│   │   └── processor.py    # ✅ EmailProcessor (Phase 5)
│   └── main.py             # ✅ CLI entry point (Phase 6)
├── tests/
│   ├── test_storage.py         # ✅ 11 passing tests
│   ├── test_gmail_client.py    # ✅ 6 passing tests
│   ├── test_agent_unit.py      # ✅ 9 unit tests
│   ├── test_agent.py           # ✅ 8 integration tests
│   ├── test_processor.py       # ✅ 7 integration tests
│   ├── test_cli.py             # ✅ 8 unit tests
│   └── test_cli_integration.py # ✅ 2 integration tests
└── examples/
    ├── run_full_workflow.py # ✅ Original workflow demo
    ├── use_processor.py     # ✅ EmailProcessor API demo
    └── use_cli.md           # ✅ CLI usage guide
```

---

## Current Features (Phases 2-6 Complete)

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

### 3. AI Newsletter Agent (Phase 4)

**NewsletterAgent Class:**
```python
from src.config import settings
from src.email_monitor import NewsletterAgent, Email

# Initialize agent
agent = NewsletterAgent(
    api_key=settings.gemini_api_key,
    model=settings.agent_model,
    temperature=settings.agent_temperature
)

# Classify email
email = Email(...)  # From GmailClient
result = agent.classify_email(email)

print(f"Is Newsletter: {result.is_newsletter}")
print(f"Confidence: {result.confidence}")  # HIGH/MEDIUM/LOW
print(f"Reason: {result.reason}")
```

**ClassificationResult:**
```python
@dataclass
class ClassificationResult:
    is_newsletter: bool                          # True if tech/AI newsletter
    confidence: Literal["HIGH", "MEDIUM", "LOW"] # Classification confidence
    reason: str                                  # Human-readable explanation
```

**Features:**
- ✅ Gemini 2.0 Flash API integration
- ✅ Structured prompting (DECISION/CONFIDENCE/REASON format)
- ✅ Tech/AI newsletter classification criteria
- ✅ Configurable temperature (0.1 for deterministic results)
- ✅ Model name normalization (auto-prepends "models/" prefix)
- ✅ Response validation (prevents None errors)
- ✅ Comprehensive error handling
- ✅ API quota management (1,500 requests/day free tier)

**Classification Criteria:**
- **YES (Newsletter):** Known tech publications, regular patterns, curated content, newsletter formatting
- **NO (Not Newsletter):** Personal emails, transactional, marketing/promotional, social notifications, one-time announcements

### 4. Complete Workflow Example (Phase 4)

```python
# Run the complete workflow: Fetch → Classify → Save
uv run python -m examples.run_full_workflow
```

**What it does:**
1. Connects to Gmail via IMAP
2. Fetches recent emails (last 7 days or since last check)
3. Classifies each email with NewsletterAgent
4. Saves newsletters to SQLite database
5. Updates last check timestamp

**Sample output:**
```
Email 1/10:
  From: newsletter@techcrunch.com
  Subject: TechCrunch Daily: AI Startups Raise $2B
  Classification: NEWSLETTER (HIGH)
  Reason: TechCrunch is a known tech publication with daily digest format
  ✓ Saved to database
```

### 5. Email Processor (Phase 5)

**EmailProcessor Class:**
```python
from src.config import settings
from src.email_monitor import EmailProcessor, GmailClient, NewsletterAgent
from src.storage import init_database, get_engine, NewsletterRepository
from sqlalchemy.orm import sessionmaker

# Setup database
init_database(settings.database_url)
engine = get_engine(settings.database_url)
Session = sessionmaker(bind=engine)
session = Session()
repo = NewsletterRepository(session)

# Initialize processor
processor = EmailProcessor(
    gmail_client=GmailClient(
        email_address=settings.email_address,
        email_password=settings.email_password
    ),
    agent=NewsletterAgent(api_key=settings.gemini_api_key),
    repository=repo
)

# Process new emails (complete workflow!)
stats = processor.process_new_emails(max_emails=50)

# Display results
print(f"Emails fetched:      {stats.emails_fetched}")
print(f"Emails processed:    {stats.emails_processed}")
print(f"Newsletters found:   {stats.newsletters_found}")
print(f"Newsletters saved:   {stats.newsletters_saved}")
print(f"Errors encountered:  {stats.errors}")
print(f"Processing time:     {stats.processing_time_seconds:.2f}s")

# Get summary
summary = processor.get_summary()
print(f"Total newsletters:   {summary['total_newsletters']}")
print(f"Last check:          {summary['last_check']}")

# Cleanup
session.close()
engine.dispose()
```

**ProcessingStats:**
```python
@dataclass
class ProcessingStats:
    emails_fetched: int                # Total emails retrieved from Gmail
    emails_processed: int              # Emails successfully classified
    newsletters_found: int             # Emails classified as newsletters
    newsletters_saved: int             # Newsletters saved to database
    errors: int                        # Errors during processing
    processing_time_seconds: float     # Total processing time
```

**Features:**
- ✅ Clean orchestration (coordinates GmailClient, NewsletterAgent, Repository)
- ✅ Incremental processing (uses last check timestamp automatically)
- ✅ First run defaults to 7-day lookback window
- ✅ Error resilience (continues processing on individual email failures)
- ✅ Comprehensive statistics tracking
- ✅ Input validation (max_emails > 0, timestamp not future)
- ✅ Timestamp update error handling
- ✅ Immutable ProcessingStats (no mutation)

**Run the example:**
```bash
uv run python -m examples.use_processor
```

### 6. CLI Application (Phase 6)

The Newsletter Monitor CLI provides a user-friendly command-line interface for monitoring Gmail newsletters.

**Basic Usage:**
```bash
# View all available options
uv run python -m src.main --help

# Test connection without processing emails
uv run python -m src.main --dry-run

# View current statistics
uv run python -m src.main --stats

# Process new emails (default: 50)
uv run python -m src.main

# Process more emails with verbose logging
uv run python -m src.main --max-emails 100 --verbose
```

**Command-Line Options:**
- `--max-emails N` - Maximum number of emails to process (default: 50)
- `--dry-run` - Test connection and show summary without processing
- `--stats` - Show current statistics without processing new emails
- `--verbose` / `-v` - Enable detailed DEBUG logging
- `--help` / `-h` - Show help message with examples

**Output Example:**
```
======================================================================
  Newsletter Monitor - AI-Powered Gmail Newsletter Detection
  Powered by Gemini 2.0 Flash
======================================================================

Processing up to 50 new emails...
This may take a few moments...

======================================================================
  Processing Complete!
======================================================================
  Emails fetched:       10
  Emails processed:     10
  Newsletters found:    3
  Newsletters saved:    3
  Errors encountered:   0
  Processing time:      12.45s

======================================================================
  Current Statistics
======================================================================
  Total newsletters stored: 15
  Last check:               2026-02-02 09:00:00

  Recent newsletters:
    - newsletter@techcrunch.com
      TechCrunch Daily: AI Startups Raise $2B
    - news@axios.com
      Axios Tech: Latest in Silicon Valley
```

**Features:**
- ✅ Three operational modes: normal, dry-run, stats-only
- ✅ Beautiful formatted output with colored logging
- ✅ Incremental processing (tracks last check automatically)
- ✅ Comprehensive error handling with helpful messages
- ✅ Resource cleanup guaranteed in all exit paths
- ✅ KeyboardInterrupt (Ctrl+C) support
- ✅ Exit codes: 0 for success, 1 for errors

**Scheduling with Cron (Linux/macOS):**
```bash
# Run every hour
0 * * * * cd /path/to/backend && uv run python -m src.main --max-emails 100
```

**Scheduling with Task Scheduler (Windows):**
```
Program: uv
Arguments: run python -m src.main --max-emails 100
Start in: C:\path\to\backend
```

See `examples/use_cli.md` for complete usage guide.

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

# Run all tests
uv run python -m tests.test_storage       # Storage layer (11 tests)
uv run python -m tests.test_gmail_client  # Gmail IMAP (6 tests)
uv run python -m tests.test_agent_unit    # AI Agent unit (9 tests)
uv run python -m tests.test_agent         # AI Agent integration (8 tests, needs quota)
uv run python -m tests.test_processor     # Email processor (7 tests, needs quota)
uv run python -m tests.test_cli           # CLI application (8 unit + 2 integration tests)

# Run the CLI
uv run python -m src.main --help          # View all options
uv run python -m src.main --dry-run       # Test connection
uv run python -m src.main                 # Process emails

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

**Run AI agent unit tests (Phase 4):**
```bash
uv run python -m tests.test_agent_unit
```

**Expected output:**
```
[PASS] All unit tests passed!
Summary:
  - Agent initialization: OK
  - Response parsing (YES/NO): OK
  - Confidence levels (HIGH/MEDIUM/LOW): OK
  - Error handling: OK
  - Model name normalization: OK
```

**Run email processor tests (Phase 5):**
```bash
uv run python -m tests.test_processor
```

**Expected output:**
```
[PASS] All EmailProcessor tests passed!
Summary:
  - Database initialization: OK
  - Component initialization: OK
  - Gmail connection: OK
  - process_new_emails: OK
  - get_summary: OK
  - Incremental processing: OK
  - Database persistence: OK
```

**Run complete workflow examples:**
```bash
uv run python -m examples.run_full_workflow  # Original demo
uv run python -m examples.use_processor      # EmailProcessor API demo
```

**Note:** Requires GEMINI_API_KEY with available quota (1,500 requests/day free tier)

**Test coverage:**
- ✅ Storage: 11 tests (CRUD, duplicates, timestamps, queries)
- ✅ Gmail IMAP: 6 integration tests (connection, fetch, filtering, ordering)
- ✅ AI Agent: 9 unit tests + 8 integration tests (classification, parsing, validation)
- ✅ Email Processor: 7 integration tests (orchestration, stats, incremental processing)
- ✅ CLI Application: 8 unit tests + 2 integration tests (args, modes, error handling)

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

**Issue:** "429 Quota exceeded" (Gemini API)
- **Fix:** Free tier has 1,500 requests/day limit
- **Wait:** Quota resets daily
- **Alternative:** Use `test_agent_unit.py` (no API calls required)
- **Note:** Integration tests and workflow demo require API quota

**Issue:** "Empty or invalid response from Gemini API"
- **Fix:** This is a safety check added in Phase 4
- **Check:** Verify GEMINI_API_KEY is valid
- **Note:** API response validation prevents None errors

**Issue:** CLI shows "Failed to connect to Gmail"
- **Fix:** Check EMAIL_ADDRESS and EMAIL_PASSWORD in `.env`
- **Check:** Verify you're using an app password (not regular Gmail password)
- **Test:** Run `uv run python -m src.main --dry-run` to test connection

**Issue:** CLI command not found or import errors
- **Fix:** Run `uv sync` to ensure all dependencies are installed
- **Check:** Use `uv run python -m src.main` (not `python src/main.py`)
- **Note:** Always run from the `backend/` directory

**Issue:** "Invalid input: max_emails must be positive"
- **Fix:** Use positive integer for `--max-emails` (e.g., `--max-emails 50`)
- **Note:** This is input validation - max_emails must be > 0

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

### ✅ Phase 3: Gmail IMAP Client (Complete)
- `src/email_monitor/gmail_client.py`
- IMAP connection via `imap-tools`
- Email fetching with timestamp filtering
- RFC Message-ID extraction
- HTML entity decoding

### ✅ Phase 4: AI Agent (Complete)
- `src/email_monitor/agent.py` - NewsletterAgent class
- Gemini 2.0 Flash integration
- Newsletter classification with confidence levels
- Structured prompt engineering
- Response parsing with validation
- Complete workflow demo
- Unit tests (9) and integration tests (8)

### ✅ Phase 5: Email Processor (Complete)
- `src/email_monitor/processor.py` - EmailProcessor class
- `src/email_monitor/processor.py` - ProcessingStats dataclass
- Workflow orchestration: Fetch → Classify → Save → Update timestamp
- Incremental processing with last check timestamp
- Error resilience (continues on individual failures)
- Input validation and comprehensive error handling
- 7 integration tests

### ✅ Phase 6: CLI Application (Complete)
- `src/main.py` - User-facing CLI with argparse
- Three modes: normal, dry-run, stats-only
- Colored logging with configurable verbosity
- Beautiful formatted output
- Resource cleanup with try/finally
- 8 unit tests + 2 integration tests

### 🔨 Phase 7: Final Documentation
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
