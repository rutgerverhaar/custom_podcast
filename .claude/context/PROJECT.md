# Newsletter Monitoring Agent

AI-powered email monitoring for Gmail that classifies tech/AI newsletters using Gemini 2.0 Flash. Backend-only (Python + UV), architected for future Next.js frontend.

**Current Status:** ✅ Phases 0-6 Complete | 🔨 Phase 7 In Progress

---

## Quick Start

```bash
cd backend
uv sync                           # Install dependencies
cp .env.example .env              # Add Gmail + Gemini credentials
# Edit .env with your credentials
```

**Note:** Gmail client operational. Use for testing email fetching and storage integration.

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

### ✅ Phase 3: Gmail Client (Complete)
**Implemented:**
- Gmail IMAP client with `imap-tools`
- OAuth-free authentication via app password
- Email fetching with timestamp filtering
- RFC Message-ID extraction with UID fallback
- HTML entity decoding for body previews
- Clean sender email extraction (no display names)
- Integration tests (6 tests, all passing)

**Files Created:**
```
src/email_monitor/
├── __init__.py
└── gmail_client.py     # GmailClient, Email dataclass

tests/
└── test_gmail_client.py # 6 integration tests
```

**GmailClient Methods:**
- `test_connection()` - Verify IMAP credentials
- `get_emails_since(timestamp, max_results)` - Fetch emails with optional date filter

**Email Dataclass:**
```python
@dataclass
class Email:
    message_id: str         # RFC Message-ID or uid-{uid}
    sender: str             # Clean email address
    subject: str            # Subject line
    received_date: datetime # Timezone-aware
    body_preview: str       # First 300 chars, HTML decoded
```

**Key Features:**
- Server-side IMAP date filtering (efficient)
- Returns emails ordered by date DESC (newest first)
- Graceful error handling (logs warnings, doesn't crash)
- Windows-compatible encoding in tests

### ✅ Phase 4: AI Agent (Complete)
**Implemented:**
- `src/email_monitor/agent.py` - NewsletterAgent class with Gemini 2.0 Flash
- `src/email_monitor/agent.py` - ClassificationResult dataclass
- Newsletter classification with confidence levels (HIGH/MEDIUM/LOW)
- Structured prompt engineering for tech/AI newsletter detection
- Response parsing with validation (DECISION/CONFIDENCE/REASON format)
- Model name normalization (auto-prepends "models/" prefix)
- Comprehensive error handling and API response validation
- Unit tests (9 tests) and integration tests (8 tests)

**Files Created:**
```
src/email_monitor/agent.py      # NewsletterAgent + ClassificationResult
tests/test_agent_unit.py         # 9 unit tests (no API calls)
tests/test_agent.py              # 8 integration tests (with API)
examples/run_full_workflow.py    # Complete workflow demo
```

**Key Features:**
- Gemini 2.0 Flash API integration
- Configurable temperature (default 0.1 for deterministic results)
- Tech/AI newsletter classification criteria
- Validates API responses (prevents None errors)
- Resource cleanup fixes (no database connection leaks)
- Uses modern timezone-aware datetime API

### ✅ Phase 5: Email Processor (Complete)
**Implemented:**
- `src/email_monitor/processor.py` - EmailProcessor orchestration class
- `src/email_monitor/processor.py` - ProcessingStats dataclass
- Complete workflow: Fetch → Classify → Save → Update timestamp
- Incremental processing with last check timestamp
- Error resilience (continues processing on individual email failures)
- Input validation (max_emails > 0, timestamp not future)
- Integration tests (7 comprehensive tests)

**Files Created:**
```
src/email_monitor/processor.py      # EmailProcessor + ProcessingStats
tests/test_processor.py              # 7 integration tests
examples/use_processor.py            # Clean API usage example
```

**Key Features:**
- Clean orchestration (coordinates components without business logic)
- Comprehensive statistics tracking (fetched, processed, found, saved, errors, time)
- Automatic incremental processing (uses repository timestamp)
- First run defaults to 7-day lookback window
- Error handling for timestamp update failures
- Immutable ProcessingStats (no mutation)

### ✅ Phase 6: CLI Application (Complete)
**Implemented:**
- `src/main.py` - User-facing CLI with argparse
- Three operational modes: normal, dry-run, stats-only
- Colored logging with configurable verbosity (loguru)
- User-friendly output formatting with banners and statistics
- Comprehensive error handling with helpful messages
- Resource cleanup with try/finally pattern
- 10 passing tests (8 unit + 2 integration)

**Files Created:**
```
src/main.py                      # CLI entry point (269 lines)
tests/test_cli.py                # 8 comprehensive tests
tests/test_cli_integration.py    # End-to-end workflow test
examples/use_cli.md              # CLI usage documentation
```

**Key Features:**
- Command-line arguments: --max-emails, --dry-run, --stats, --verbose
- Beautiful formatted output with banners and aligned columns
- Guaranteed resource cleanup in all exit paths (including errors)
- Exit codes: 0 for success, 1 for errors
- KeyboardInterrupt (Ctrl+C) support
- Helpful troubleshooting messages

### 🔨 Phase 7: Documentation (Pending)
**Planned:**
- Enhanced README with complete setup
- Troubleshooting guide

---

## Current Architecture

**Implemented:**
```
Settings (Pydantic) ✅
    ↓
GmailClient (IMAP) ✅ → Email → NewsletterAgent (Gemini) ✅ → ClassificationResult
                                                                      ↓
                                                         Repository (SQLAlchemy) ✅ → SQLite ✅
```

**Full Architecture (current):**
```
User runs CLI ✅ → EmailProcessor ✅
                      ├→ GmailClient (IMAP) ✅
                      ├→ NewsletterAgent (Gemini) ✅
                      └→ Repository (SQLite) ✅
```

---

## Environment Variables

**Currently Used:**
```bash
# Gmail IMAP (Phase 3)
EMAIL_ADDRESS=you@gmail.com
EMAIL_PASSWORD=xxxx-xxxx-xxxx-xxxx  # 16-char app password
IMAP_SERVER=imap.gmail.com
IMAP_PORT=993

# Database (Phase 2)
DATABASE_URL=sqlite:///./newsletter_monitor.db

# Logging
LOG_LEVEL=INFO

# Future use (Phase 4+)
GEMINI_API_KEY=xxx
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
[PASS] All storage tests passed!
- 11/11 tests passing
```

**Run Gmail client tests:**
```bash
cd backend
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

**Run AI agent unit tests:**
```bash
cd backend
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

**Run email processor tests:**
```bash
cd backend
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

**Run CLI tests:**
```bash
cd backend
uv run python -m tests.test_cli
uv run python -m tests.test_cli_integration
```

**Expected output:**
```
[PASS] All CLI tests passed! (8/8)
[PASS] CLI integration test complete!
Summary:
  - Help output: OK
  - Module imports: OK
  - Argument parsing: OK
  - Dry-run mode: OK
  - Stats mode: OK
```

**Run complete workflow examples:**
```bash
cd backend
uv run python -m examples.run_full_workflow  # Original demo
uv run python -m examples.use_processor      # Clean EmailProcessor API
```
*Note: Requires API quota. Demonstrates: Fetch → Classify → Save*

**Test coverage:**
- ✅ Database layer: 11 tests passing
- ✅ Gmail IMAP: 6 integration tests passing
- ✅ AI Agent: 9 unit tests + 8 integration tests passing
- ✅ Email Processor: 7 integration tests passing
- ✅ CLI Application: 8 unit tests + 2 integration tests passing

---

## Development Commands

```bash
# Install dependencies
uv sync

# Add new dependency
uv add <package>

# Run all tests
uv run python -m tests.test_storage      # Storage layer
uv run python -m tests.test_gmail_client # Gmail IMAP

# Test Gmail connection
uv run python -c "
from src.config import settings
from src.email_monitor import GmailClient
client = GmailClient(settings.email_address, settings.email_password)
print('Connected:', client.test_connection())
"

# Interactive Python REPL
uv run python
```

---

## Key Design Decisions

| Choice | Why | Status |
|--------|-----|--------|
| **Gmail IMAP** | Simple app password vs OAuth2 complexity | ✅ Implemented |
| **Gemini 2.0 Flash** | Free tier (1.5K/day), fast, structured output | ✅ Implemented |
| **SQLite** | Zero config, easy PostgreSQL migration via SQLAlchemy | ✅ Implemented |
| **UV** | 10-100x faster than pip, modern tooling | ✅ Implemented |
| **Repository Pattern** | Clean data access, testable | ✅ Implemented |
| **Timezone-safe timestamps** | Prevents naive/aware datetime comparison errors | ✅ Implemented |
| **Structured Prompting** | DECISION/CONFIDENCE/REASON format for reliable parsing | ✅ Implemented |
| **Low Temperature (0.1)** | Deterministic, consistent classifications | ✅ Implemented |

---

## Project Structure (Current)

```
backend/
├── pyproject.toml              # UV dependencies
├── uv.lock                     # Reproducible builds
├── .env                        # Secrets (gitignored)
├── .env.example                # Template
├── .gitignore                  # Python/IDE/secrets
├── README.md                   # User guide
├── src/
│   ├── __init__.py
│   ├── config/
│   │   ├── __init__.py
│   │   └── settings.py         # ✅ Pydantic settings
│   ├── storage/
│   │   ├── __init__.py
│   │   ├── models.py           # ✅ SQLAlchemy models
│   │   └── repository.py       # ✅ Data access layer
│   ├── email_monitor/
│   │   ├── __init__.py
│   │   ├── gmail_client.py     # ✅ Gmail IMAP client
│   │   ├── agent.py            # ✅ NewsletterAgent (Phase 4)
│   │   └── processor.py        # ✅ EmailProcessor (Phase 5)
│   └── main.py                 # ✅ CLI entry point (Phase 6)
├── tests/
│   ├── __init__.py
│   ├── test_storage.py         # ✅ 11 passing tests
│   ├── test_gmail_client.py    # ✅ 6 passing tests
│   ├── test_agent_unit.py      # ✅ 9 unit tests
│   ├── test_agent.py           # ✅ 8 integration tests
│   ├── test_processor.py       # ✅ 7 integration tests
│   ├── test_cli.py             # ✅ 8 unit tests
│   └── test_cli_integration.py # ✅ 2 integration tests
└── examples/
    ├── __init__.py
    ├── run_full_workflow.py    # ✅ Complete workflow demo
    ├── use_processor.py        # ✅ EmailProcessor API demo
    ├── use_cli.md              # ✅ CLI usage guide
    └── test_agent_example.py   # Manual testing example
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
/execute phase=7  # Final documentation updates
```

**To use the CLI:**
```bash
cd backend
uv run python -m src.main --help          # View all options
uv run python -m src.main --dry-run       # Test connection
uv run python -m src.main --stats         # View statistics
uv run python -m src.main                 # Process emails (default 50)
uv run python -m src.main --max-emails 100 --verbose  # Process 100 with debug logs
```

**To test current implementation:**
```bash
cd backend
uv run python -m tests.test_storage       # Phase 2
uv run python -m tests.test_gmail_client  # Phase 3
uv run python -m tests.test_agent_unit    # Phase 4 (unit)
uv run python -m tests.test_agent         # Phase 4 (integration - requires quota)
uv run python -m tests.test_processor     # Phase 5 (integration - requires quota)
uv run python -m tests.test_cli           # Phase 6 (unit + integration)
```
