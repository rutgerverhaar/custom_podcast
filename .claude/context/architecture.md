# Newsletter Monitoring Agent - Architecture

## Project Overview

AI-powered email monitoring system that identifies tech/AI newsletters from Hotmail inbox using LLM-based classification.

**Current Scope:** Backend only (Python)
**Future Scope:** Next.js frontend with REST API

---

## High-Level Architecture

```mermaid
flowchart TB
    subgraph Entry["🚀 ENTRY POINT"]
        CLI[CLI: main.py]
        LOGS[Loguru Logger]
    end

    subgraph Core["🔄 PROCESSING PIPELINE"]
        PROC[EmailProcessor]
        ORCH[Orchestrator<br/>- Timestamp mgmt<br/>- Stats tracking]
    end

    subgraph Services["⚙️ SERVICES"]
        GRAPH[GraphEmailClient<br/>Microsoft Graph API]
        AGENT[NewsletterAgent<br/>Gemini 2.0 Flash]
        REPO[NewsletterRepository<br/>SQLAlchemy]
    end

    subgraph Storage["💾 STORAGE"]
        DB[(SQLite Database)]
        STATE[MonitorState Table<br/>Timestamp tracking]
        NEWS[Newsletter Table<br/>Email metadata]
    end

    subgraph External["🌐 EXTERNAL APIs"]
        MSGRAPH[Microsoft Graph API<br/>OAuth2 + Email Access]
        GEMINI[Google Gemini API<br/>LLM Classification]
    end

    CLI --> PROC
    PROC --> ORCH
    ORCH --> GRAPH
    ORCH --> AGENT
    ORCH --> REPO

    GRAPH --> MSGRAPH
    AGENT --> GEMINI
    REPO --> DB
    DB --> STATE
    DB --> NEWS

    LOGS -.-> CLI
    LOGS -.-> PROC
    LOGS -.-> GRAPH
    LOGS -.-> AGENT
```

---

## Component Deep Dive

### 1. Entry Point: `main.py`

**Responsibilities:**
- Load environment configuration
- Initialize database (create tables if needed)
- Instantiate all components (client, agent, repository)
- Setup logging (console + file)
- Execute processing workflow
- Display results summary

**Flow:**
```python
1. setup_logging()
2. init_database(settings.database_url)
3. create GraphEmailClient(azure_credentials)
4. create NewsletterAgent(gemini_api_key)
5. create NewsletterRepository(db_session)
6. create EmailProcessor(client, agent, repo)
7. stats = await processor.process_new_emails()
8. display_summary(stats)
```

---

### 2. Email Processing Pipeline: `EmailProcessor`

**Architecture Pattern:** Orchestrator / Coordinator

**Workflow:**
```mermaid
sequenceDiagram
    participant M as main.py
    participant P as EmailProcessor
    participant R as Repository
    participant G as GraphClient
    participant A as Agent

    M->>P: process_new_emails()
    P->>R: get_last_check_timestamp()
    R-->>P: last_timestamp or None

    P->>G: get_emails_since(last_timestamp)
    G-->>P: List[Email]

    loop For each email
        P->>A: classify(sender, subject, preview)
        A-->>P: ClassificationResult

        alt is_newsletter == True
            P->>R: save_newsletter(email, classification)
            R-->>P: Newsletter or None (if duplicate)
        end
    end

    P->>R: update_last_check_timestamp(now)
    P-->>M: stats{total, found, saved}
```

**Key Logic:**
- **Incremental Processing:** Only fetches emails since `last_check_timestamp`
- **Idempotency:** Duplicate `message_id` handling in repository
- **Statistics:** Tracks total emails, newsletters found, newsletters saved

---

### 3. Microsoft Graph Email Client: `GraphEmailClient`

**Authentication:** OAuth2 via Client Secret Credential

```python
ClientSecretCredential(
    tenant_id=tenant_id,
    client_id=client_id,
    client_secret=client_secret
)
```

**Email Fetching:**
```python
# Graph API Query
GET https://graph.microsoft.com/v1.0/me/messages
?$filter=receivedDateTime ge 2026-01-31T00:00:00Z
&$select=id,from,subject,receivedDateTime,bodyPreview
&$orderby=receivedDateTime DESC
&$top=50
```

**Response Parsing:**
```python
Email(
    message_id=msg.id,
    sender=msg.from_.email_address.address,
    subject=msg.subject,
    received_date=msg.received_date_time,
    body_preview=msg.body_preview
)
```

**Trade-offs:**
| Decision | Pros | Cons |
|----------|------|------|
| Client Secret Auth | Simple, server-to-server | Less secure than cert, requires secret rotation |
| Filter at API | Efficient, less data transfer | Requires correct timestamp formatting |
| bodyPreview only | Fast, no full body parsing | Limited context for agent (300 chars) |

---

### 4. AI Agent: `NewsletterAgent`

**Model:** Gemini 2.0 Flash Experimental
**Temperature:** 0.1 (deterministic)
**Max Tokens:** 200 (efficient)

**Prompt Template:**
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

Respond in EXACTLY this format:
DECISION: [YES or NO]
CONFIDENCE: [HIGH, MEDIUM, or LOW]
REASON: [One sentence explanation]
```

**Response Parsing:**
```python
# Regex extraction
DECISION: (YES|NO)
CONFIDENCE: (HIGH|MEDIUM|LOW)
REASON: (.+)

→ ClassificationResult(is_newsletter, confidence, reason)
```

**Why Gemini 2.0 Flash?**
- ✅ Free tier: 1,500 requests/day
- ✅ Fast inference (~1-2s per email)
- ✅ Good accuracy for classification tasks
- ✅ Structured output with reasoning
- ❌ API dependency (requires internet)

**Fallback Strategy:**
```python
try:
    result = model.generate_content(prompt)
except Exception as e:
    return ClassificationResult(
        is_newsletter=False,
        confidence=Confidence.LOW,
        reason=f"Error: {e}"
    )
```

---

### 5. Storage Layer: `NewsletterRepository`

**Pattern:** Repository Pattern (abstracts data access)

**Models (SQLAlchemy):**

**Newsletter Table:**
```python
class Newsletter(Base):
    __tablename__ = "newsletters"

    id = Column(Integer, primary_key=True)
    message_id = Column(String(512), unique=True, index=True)
    sender = Column(String(256), index=True)
    subject = Column(Text)
    received_date = Column(DateTime, index=True)
    body_preview = Column(Text)
    classification_confidence = Column(String(20))  # HIGH/MEDIUM/LOW
    classification_reason = Column(Text)
    created_at = Column(DateTime, server_default=func.now())
```

**MonitorState Table:**
```python
class MonitorState(Base):
    __tablename__ = "monitor_state"

    id = Column(Integer, primary_key=True)
    last_check_timestamp = Column(DateTime)
    updated_at = Column(DateTime, server_default=func.now())
```

**Repository Methods:**

| Method | Purpose | Returns |
|--------|---------|---------|
| `save_newsletter()` | Save classified newsletter | `Newsletter` or `None` (duplicate) |
| `get_last_check_timestamp()` | Get last processing time | `datetime` or `None` |
| `update_last_check_timestamp()` | Update after processing | `None` |
| `get_all_newsletters(limit)` | Retrieve newsletters | `List[Newsletter]` |

**Duplicate Handling:**
```python
try:
    session.add(newsletter)
    session.commit()
except IntegrityError:  # Unique constraint on message_id
    session.rollback()
    return None
```

---

## Configuration Management

**Pattern:** Pydantic Settings (12-factor app)

```python
class Settings(BaseSettings):
    # Azure/Microsoft Graph
    azure_client_id: str
    azure_client_secret: str
    azure_tenant_id: str = "common"
    email_address: str

    # Gemini API
    gemini_api_key: str

    # Database
    database_url: str = "sqlite:///./newsletter_monitor.db"

    # Agent
    agent_model: str = "gemini-2.0-flash-exp"
    agent_temperature: float = 0.1

    # Logging
    log_level: str = "INFO"

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=False
    )
```

**Environment Variables (.env):**
```bash
AZURE_CLIENT_ID=xxx
AZURE_CLIENT_SECRET=xxx
AZURE_TENANT_ID=common
EMAIL_ADDRESS=you@hotmail.com
GEMINI_API_KEY=xxx
DATABASE_URL=sqlite:///./newsletter_monitor.db
LOG_LEVEL=INFO
```

---

## Data Flow: End-to-End

```mermaid
sequenceDiagram
    participant User
    participant Main as main.py
    participant Proc as EmailProcessor
    participant Graph as GraphEmailClient
    participant Agent as NewsletterAgent
    participant Repo as Repository
    participant DB as SQLite

    User->>Main: uv run python -m src.main
    Main->>Repo: get_last_check_timestamp()
    Repo->>DB: SELECT last_check_timestamp
    DB-->>Repo: 2026-01-31 12:00:00
    Repo-->>Main: datetime

    Main->>Graph: get_emails_since(datetime)
    Graph->>Graph: Build Graph API query with filter
    Graph-->>Main: [Email1, Email2, ...]

    loop For each email
        Main->>Agent: classify(sender, subject, preview)
        Agent->>Agent: Build prompt
        Agent->>Agent: Call Gemini API
        Agent->>Agent: Parse response
        Agent-->>Main: ClassificationResult

        alt is_newsletter == True
            Main->>Repo: save_newsletter(email, result)
            Repo->>DB: INSERT INTO newsletters
            DB-->>Repo: Success or Duplicate
            Repo-->>Main: Newsletter or None
        end
    end

    Main->>Repo: update_last_check_timestamp(now)
    Repo->>DB: INSERT INTO monitor_state
    DB-->>Repo: OK

    Main->>User: Display stats + recent newsletters
```

---

## Technology Decisions & Trade-offs

### Microsoft Graph API vs IMAP

| Aspect | Graph API | IMAP |
|--------|-----------|------|
| **Auth** | OAuth2 (required) | Basic auth (deprecated) |
| **Features** | Rich API, webhooks | Standard protocol |
| **Query** | Filter server-side | Fetch + filter client-side |
| **Setup** | Azure app registration (5 min) | App passwords (if supported) |
| **Choice** | ✅ **Graph API** | ❌ Deprecated for Hotmail |

### LLM Choice: Gemini 2.0 Flash

| Aspect | Gemini | Claude Haiku | GPT-4o Mini |
|--------|--------|--------------|-------------|
| **Cost** | Free tier (1.5K/day) | $0.25/1M tokens | $0.15/1M tokens |
| **Speed** | Fast (~1-2s) | Very fast (~1s) | Fast (~1-2s) |
| **Quality** | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ |
| **Free Tier** | ✅ | ❌ | ❌ |
| **Choice** | ✅ **Gemini** (free + good) | Upgrade later | Upgrade later |

### Storage: SQLite vs PostgreSQL

| Aspect | SQLite | PostgreSQL |
|--------|--------|------------|
| **Setup** | Zero config, single file | Requires server |
| **Performance** | Good for < 100K rows | Excellent for millions |
| **Concurrent Writes** | Limited | Excellent |
| **Migration** | Easy (SQLAlchemy) | 1-line config change |
| **Choice** | ✅ **Start SQLite** | Migrate when needed |

### Package Manager: UV vs pip

| Aspect | UV | pip |
|--------|-----|-----|
| **Speed** | 10-100x faster | Standard |
| **Lock File** | `uv.lock` (reproducible) | Manual freeze |
| **Compatibility** | `pyproject.toml` | `requirements.txt` |
| **Modern** | Rust-based, 2024 | Python, 2008 |
| **Choice** | ✅ **UV** | Legacy |

---

## Future Architecture Enhancements

### Phase 2: FastAPI Backend

```python
# src/api/routes.py
@router.get("/newsletters")
async def get_newsletters(limit: int = 50):
    return repo.get_all_newsletters(limit)

@router.post("/process")
async def trigger_processing():
    stats = await processor.process_new_emails()
    return stats
```

### Phase 3: Real-time Monitoring (Webhooks)

```mermaid
graph LR
    Hotmail[Hotmail Inbox] -->|New Email Event| Webhook[Graph API Webhook]
    Webhook --> API[FastAPI Endpoint]
    API --> Processor[EmailProcessor]
    Processor --> Agent[NewsletterAgent]
    Agent --> DB[(Database)]
```

**Setup:**
1. Create Graph API subscription for mailbox
2. Implement webhook endpoint (`/webhooks/email`)
3. Process emails in real-time vs polling

### Phase 4: Next.js Frontend

```
┌─────────────────────────────────────────┐
│          Next.js Frontend               │
│  - Dashboard (newsletter list)          │
│  - Filters (by sender, date)            │
│  - Search                               │
│  - Settings (agent prompts)             │
└─────────────────┬───────────────────────┘
                  │ REST API
┌─────────────────▼───────────────────────┐
│          FastAPI Backend                │
│  - GET  /newsletters                    │
│  - POST /process                        │
│  - GET  /stats                          │
│  - PUT  /settings                       │
└─────────────────┬───────────────────────┘
                  │
┌─────────────────▼───────────────────────┐
│       PostgreSQL Database               │
└─────────────────────────────────────────┘
```

### Phase 5: Production Deployment

**Docker Compose:**
```yaml
services:
  backend:
    build: ./backend
    environment:
      - DATABASE_URL=postgresql://...
    depends_on:
      - postgres

  postgres:
    image: postgres:16
    volumes:
      - pgdata:/var/lib/postgresql/data

  frontend:
    build: ./frontend
    ports:
      - "3000:3000"
```

**Secrets Management:**
- **Dev:** `.env` file
- **Prod:** Azure Key Vault or Docker secrets

---

## Key Architectural Patterns

1. **Repository Pattern:** Abstract data access (easy to swap SQLite → PostgreSQL)
2. **Strategy Pattern:** (Future) Different classification strategies
3. **Factory Pattern:** (Future) TTS provider factory if adding audio summaries
4. **Dependency Injection:** Components receive dependencies via constructor
5. **12-Factor App:** Configuration via environment variables

---

## Success Metrics

**Technical:**
- ✅ Email fetching: < 2s for 50 emails
- ✅ Agent classification: < 2s per email
- ✅ Total processing time: < 5 min for 100 emails
- ✅ Database queries: < 100ms

**Functional:**
- ✅ Accuracy: > 90% precision on newsletter detection
- ✅ Duplicates: 0% duplicate newsletters in DB
- ✅ Incremental: Only process new emails since last run

**Operational:**
- ✅ Logging: Clear logs for debugging
- ✅ Error handling: Graceful failures, no crashes
- ✅ Documentation: README sufficient for new users
