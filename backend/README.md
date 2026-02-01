# Newsletter Monitor - Backend

AI-powered Gmail inbox monitoring that identifies tech/AI newsletters using Gemini 2.0 Flash.

## Quick Start

```bash
# 1. Install dependencies
uv sync

# 2. Setup credentials (see Prerequisites)
cp .env.example .env
# Edit .env with your Gmail app password and Gemini API key

# 3. Run
uv run python -m src.main
```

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
EMAIL_PASSWORD=abcdefghijklmnop  # 16-char app password
GEMINI_API_KEY=your-gemini-key
DATABASE_URL=sqlite:///./newsletter_monitor.db
LOG_LEVEL=INFO
```

## Architecture

```
CLI → EmailProcessor
        ├→ GmailClient (IMAP)
        ├→ NewsletterAgent (Gemini)
        └→ Repository (SQLite)
```

## Project Structure

```
backend/
├── pyproject.toml          # UV dependencies
├── .env                    # Secrets (gitignored)
├── src/
│   ├── main.py             # CLI entry point
│   ├── config/
│   │   └── settings.py     # Environment config
│   ├── email_monitor/      # (Phase 3-5)
│   └── storage/            # (Phase 2)
└── tests/
```

## Development

```bash
# Add dependency
uv add <package>

# Sync environment
uv sync

# Run application
uv run python -m src.main

# Run tests (future)
uv run pytest tests/
```

## Configuration

All settings are loaded from `.env` file via Pydantic Settings:

| Variable | Description | Default |
|----------|-------------|---------|
| `EMAIL_ADDRESS` | Gmail address | Required |
| `EMAIL_PASSWORD` | Gmail app password | Required |
| `GEMINI_API_KEY` | Gemini API key | Required |
| `DATABASE_URL` | SQLite connection | `sqlite:///./newsletter_monitor.db` |
| `LOG_LEVEL` | Logging level | `INFO` |
| `IMAP_SERVER` | IMAP server | `imap.gmail.com` |
| `IMAP_PORT` | IMAP port | `993` |
| `AGENT_MODEL` | Gemini model | `gemini-2.0-flash-exp` |
| `AGENT_TEMPERATURE` | LLM temperature | `0.1` |

## Troubleshooting

**Issue:** "Settings validation error"
- **Fix:** Ensure `.env` file exists and contains all required variables

**Issue:** "Gmail authentication failed"
- **Fix:** Verify app password is correct (16 chars, no spaces)
- Ensure 2FA is enabled on your Google account

**Issue:** "Gemini API quota exceeded"
- **Fix:** Free tier = 1,500 requests/day
- Upgrade to paid tier if needed

## Next Steps

- **Phase 2:** Database models and repository
- **Phase 3:** Gmail IMAP client
- **Phase 4:** AI agent for classification
- **Phase 5:** Email processor
- **Phase 6:** CLI application

## License

MIT
