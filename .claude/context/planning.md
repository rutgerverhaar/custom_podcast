# Implementation Plan: Newsletter Monitoring Agent

## Project Overview

**Goal:** Build an AI-powered email monitoring agent that identifies tech/AI newsletters from Hotmail inbox using LLM-based classification.

**Scope:** Backend only (Python), with architecture ready for future Next.js frontend integration.

**Tech Stack:**
- **Email Access:** Microsoft Graph API (OAuth2)
- **AI Classification:** Google Gemini 2.0 Flash
- **Storage:** SQLite (easy migration to PostgreSQL)
- **Package Manager:** UV (modern Python package manager)
- **API Framework (future):** FastAPI

---

## Design Decisions

### Why Microsoft Graph API?
- Official Microsoft API for Hotmail/Outlook access
- OAuth2 required (basic auth deprecated)
- Supports webhooks for future real-time monitoring
- Rich query capabilities (filter emails at API level)

### Why Gemini 2.0 Flash?
- Free tier: 1,500 requests/day (sufficient for email monitoring)
- Fast inference
- Good quality for classification tasks
- Easy to swap for Claude/OpenAI later

### Why Agent-Based Classification?
- More flexible than hardcoded rules
- Adapts to new newsletter formats
- Provides reasoning for debugging
- Can evolve with few-shot learning

### Why SQLite → PostgreSQL Path?
- SQLite: Lightweight, zero-config, single file
- SQLAlchemy ORM: Swap database with 1-line config change
- Production-ready migration path

### Why UV?
- Faster than pip
- Modern dependency resolution
- Lock file for reproducibility
- Compatible with standard `pyproject.toml`

---

## Architecture Layers

```
┌─────────────────────────────────────────────┐
│         CLI Entry Point (main.py)           │
│  - Logging setup                            │
│  - Component initialization                 │
│  - Execution orchestration                  │
└──────────────────┬──────────────────────────┘
                   │
┌──────────────────▼──────────────────────────┐
│      EmailProcessor (processor.py)          │
│  - Orchestrates workflow                    │
│  - Timestamp management                     │
│  - Statistics tracking                      │
└──┬───────────────┬────────────────────────┬─┘
   │               │                        │
   │               │                        │
┌──▼─────────┐ ┌──▼──────────┐ ┌──────────▼──┐
│ GraphEmail │ │  Newsletter │ │  Newsletter │
│   Client   │ │    Agent    │ │  Repository │
│            │ │             │ │             │
│ - OAuth2   │ │ - Gemini    │ │ - Save      │
│ - Fetch    │ │ - Classify  │ │ - Retrieve  │
│   emails   │ │ - Parse     │ │ - Timestamp │
└──────┬─────┘ └──────┬──────┘ └──────┬──────┘
       │              │               │
       │              │               │
┌──────▼──────┐ ┌─────▼──────┐ ┌──────▼──────┐
│  Microsoft  │ │   Gemini   │ │   SQLite    │
│  Graph API  │ │  2.0 Flash │ │  Database   │
└─────────────┘ └────────────┘ └─────────────┘
```

---

## Implementation Phases

### Phase 0: Prerequisites (10 min)
**Manual Setup:**
- Azure app registration
- API permissions (Mail.Read, User.Read, offline_access)
- Client secret generation
- Gemini API key from Google AI Studio

### Phase 1: Project Foundation (15 min)
**Deliverables:**
- UV project initialization (`uv init`)
- Directory structure (src/, tests/, logs/)
- Dependencies installation
- Pydantic settings configuration
- README with setup instructions

**Files:**
```
backend/
├── pyproject.toml
├── .env.example
├── .gitignore
├── README.md
└── src/config/settings.py
```

### Phase 2: Database Layer (20 min)
**Deliverables:**
- SQLAlchemy models (Newsletter, MonitorState)
- Repository pattern implementation
- Duplicate detection
- Timestamp tracking

**Files:**
```
src/storage/
├── models.py
└── repository.py
```

### Phase 3: Microsoft Graph Client (25 min)
**Deliverables:**
- OAuth2 authentication (MSAL)
- Email fetching with timestamp filtering
- Connection testing
- Error handling

**Files:**
```
src/email_monitor/
└── graph_client.py
```

### Phase 4: AI Agent (20 min)
**Deliverables:**
- Gemini client integration
- Newsletter classification logic
- Prompt engineering for tech/AI detection
- Response parsing (YES/NO, confidence, reason)

**Files:**
```
src/email_monitor/
└── agent.py
```

### Phase 5: Processing Pipeline (20 min)
**Deliverables:**
- Workflow orchestration
- Fetch → Classify → Store pipeline
- Statistics generation
- Incremental processing

**Files:**
```
src/email_monitor/
└── processor.py
```

### Phase 6: Main Entry Point (15 min)
**Deliverables:**
- CLI application
- Logging configuration (loguru)
- Processing summary display
- Error handling

**Files:**
```
src/
└── main.py
```

### Phase 7: Documentation (10 min)
**Deliverables:**
- Complete README with UV instructions
- Azure setup walkthrough
- Troubleshooting guide
- Database schema documentation

---

## Data Flow

```
1. User runs: uv run python -m src.main

2. main.py:
   - Loads settings from .env
   - Initializes database (creates tables if needed)
   - Creates GraphEmailClient, NewsletterAgent, Repository
   - Creates EmailProcessor with all dependencies

3. EmailProcessor.process_new_emails():
   - Gets last_check_timestamp from database
   - Fetches emails since timestamp from Graph API
   - For each email:
     a. Agent classifies (is_newsletter: YES/NO)
     b. If YES: Save to database
   - Updates last_check_timestamp
   - Returns statistics

4. main.py:
   - Displays summary
   - Shows recent newsletters
   - Exits
```

---

## Database Schema

### Table: newsletters
```sql
CREATE TABLE newsletters (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    message_id TEXT UNIQUE NOT NULL,
    sender TEXT NOT NULL,
    subject TEXT NOT NULL,
    received_date TIMESTAMP NOT NULL,
    body_preview TEXT,
    classification_confidence TEXT,  -- HIGH/MEDIUM/LOW
    classification_reason TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    INDEX idx_sender (sender),
    INDEX idx_received_date (received_date),
    INDEX idx_message_id (message_id)
);
```

### Table: monitor_state
```sql
CREATE TABLE monitor_state (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    last_check_timestamp TIMESTAMP NOT NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

---

## Configuration

### Environment Variables (.env)
```bash
# Azure App Registration
AZURE_CLIENT_ID=<client-id>
AZURE_CLIENT_SECRET=<client-secret>
AZURE_TENANT_ID=common  # or specific tenant

# Email Account
EMAIL_ADDRESS=your-email@hotmail.com

# Gemini API
GEMINI_API_KEY=<api-key>

# Database
DATABASE_URL=sqlite:///./newsletter_monitor.db

# Logging
LOG_LEVEL=INFO
```

### Agent Configuration
```python
# settings.py
agent_model = "gemini-2.0-flash-exp"
agent_temperature = 0.1  # Low for deterministic classification
```

---

## Agent Prompt Strategy

```
Analyze this email and determine if it's a TECH or AI newsletter.

A newsletter is typically:
- Automated/bulk content sent regularly (daily/weekly/monthly)
- From tech publications, companies, or content platforms
- Contains curated articles, updates, or educational content
- Has subjects like "Weekly Digest", "This Week in AI", "Tech Roundup"

FROM: {sender}
SUBJECT: {subject}
PREVIEW: {body_preview[:300]}

Respond with:
DECISION: [YES or NO]
CONFIDENCE: [HIGH, MEDIUM, or LOW]
REASON: [One sentence explanation]
```

**Temperature:** 0.1 (deterministic)
**Max Output Tokens:** 200 (efficient)

---

## Dependencies (UV)

```bash
# Email & Microsoft Graph
uv add msal msgraph-sdk azure-identity

# LLM Agent
uv add google-generativeai

# Storage
uv add sqlalchemy alembic

# Configuration
uv add pydantic pydantic-settings python-dotenv

# Utilities
uv add python-dateutil loguru pytz
```

---

## Future Enhancements

### Short-term (Next Iterations)
- [ ] FastAPI REST endpoints for frontend
- [ ] Newsletter topic extraction (NLP)
- [ ] Email summarization with LLM
- [ ] Export to Markdown/PDF

### Medium-term
- [ ] Webhooks for real-time monitoring (Graph API subscriptions)
- [ ] Duplicate detection (fuzzy matching)
- [ ] Multi-account support
- [ ] Newsletter categorization (AI/ML/Cloud/DevOps)

### Long-term (Production)
- [ ] PostgreSQL migration
- [ ] Containerization (Docker)
- [ ] Async processing (Celery/RQ)
- [ ] Monitoring & alerting
- [ ] Azure Key Vault for secrets
- [ ] Next.js frontend with dashboard

---

## Testing Strategy

### Phase-by-Phase Testing
Each phase has specific test scripts:
```bash
# Phase 2: Storage
uv run python test_storage.py

# Phase 3: Graph API
uv run python test_graph.py

# Phase 4: Agent
uv run python test_agent.py

# Phase 6: End-to-end
uv run python -m src.main
```

### Future Test Suite
```bash
# Unit tests
uv run pytest tests/unit/

# Integration tests
uv run pytest tests/integration/

# Coverage
uv run pytest --cov=src tests/
```

---

## Rollback Strategy

**Safe stopping points:**
1. After Phase 1: Have project structure
2. After Phase 2: Have database layer (can test storage)
3. After Phase 5: Have working integration tests
4. After Phase 6: Have functional CLI app
5. After Phase 7: Production-ready documentation

**Recovery:**
- UV lock file ensures reproducible environment
- Git commits after each phase
- SQLite database is a single file (easy backup)

---

## Success Criteria

### Phase Completion
- ✅ All tasks in phase completed
- ✅ Phase-specific tests pass
- ✅ No blocking errors
- ✅ Code follows project conventions

### Project Completion
- ✅ Can authenticate with Microsoft Graph
- ✅ Can fetch emails from Hotmail inbox
- ✅ AI agent classifies newsletters accurately
- ✅ Newsletters saved to database
- ✅ Timestamp tracking works (incremental processing)
- ✅ CLI displays clear output
- ✅ Documentation is complete and accurate

---

## Estimated Timeline

| Phase | Time | Cumulative |
|-------|------|------------|
| Phase 0 | 10 min | 10 min |
| Phase 1 | 15 min | 25 min |
| Phase 2 | 20 min | 45 min |
| Phase 3 | 25 min | 70 min |
| Phase 4 | 20 min | 90 min |
| Phase 5 | 20 min | 110 min |
| Phase 6 | 15 min | 125 min |
| Phase 7 | 10 min | 135 min |

**Total:** ~2.5 hours (with testing)

---

## Notes

- **On-demand monitoring:** User runs CLI manually (no scheduled tasks yet)
- **Incremental processing:** Only process emails since last check
- **Lightweight:** SQLite, no external services except APIs
- **Production path:** Architecture supports scaling (async, PostgreSQL, Docker)
- **UV-first:** All commands use UV, no pip references
