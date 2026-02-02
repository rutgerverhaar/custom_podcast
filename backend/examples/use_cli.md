# CLI Usage Guide

The Newsletter Monitor CLI provides a command-line interface for monitoring Gmail newsletters and managing personalized recommendations.

## Quick Reference

```bash
# Core commands
uv run python -m src.main                    # Process emails
uv run python -m src.main --dry-run          # Test connection
uv run python -m src.main --stats            # View statistics

# Personalization (Phase 8)
uv run python -m src.main --onboarding       # Set up preferences
uv run python -m src.main --reset-preferences # Clear all data
```

---

## Email Processing

### Process New Emails
```bash
uv run python -m src.main
```
Processes emails (default: 1), classifies them with AI, and saves newsletters to the database.

### Process Multiple Emails
```bash
uv run python -m src.main --max-emails 50
```
Process up to 50 emails in one run.

### Test Connection (Dry Run)
```bash
uv run python -m src.main --dry-run
```
Tests Gmail connection and shows statistics without processing. Useful for:
- Verifying credentials
- Checking system setup
- Viewing database stats

### View Statistics Only
```bash
uv run python -m src.main --stats
```
Shows current statistics without processing new emails.

### Verbose Logging
```bash
uv run python -m src.main --verbose
uv run python -m src.main --max-emails 50 --verbose
```
Enables DEBUG-level logging for troubleshooting.

---

## Personalization (Phase 8)

### Set Up Preferences
```bash
uv run python -m src.main --onboarding
```

Interactive questionnaire to configure your interests:

1. **Select Topics** - Choose from 12 predefined categories
2. **Assign Priorities** - Rank as HIGH, MEDIUM, or LOW

Example session:
```
Select topics you're interested in:
 1. AI & Machine Learning
 2. Software Development / Programming
 3. Cloud & DevOps (AWS, Azure, GCP)
...

Enter numbers (comma-separated): 1,2,5

Assign priority to your selected topics:
HIGH priority (enter numbers): 1
MEDIUM priority (enter numbers): 2
LOW priority (enter numbers): 5

Preferences saved!
```

### Reset All Preferences
```bash
uv run python -m src.main --reset-preferences
```
Clears all user preferences and article feedback. Use this to start fresh.

---

## Output Examples

### Normal Processing
```
======================================================================
  Newsletter Monitor - AI-Powered Gmail Newsletter Detection
  Powered by Gemini 2.0 Flash
======================================================================

Processing up to 50 new emails...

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
```

### Dry Run Mode
```
======================================================================
  Newsletter Monitor
======================================================================

[DRY RUN MODE] Connection successful. No emails processed.

======================================================================
  Current Statistics
======================================================================
  Total newsletters stored: 15
  Last check:               2026-02-02 08:00:00
```

---

## Command Options

| Option | Description | Default |
|--------|-------------|---------|
| `--max-emails N` | Maximum emails to process | 1 |
| `--dry-run` | Test connection only | - |
| `--stats` | Show statistics only | - |
| `--verbose` / `-v` | Enable DEBUG logging | - |
| `--onboarding` | Set up user preferences | - |
| `--reset-preferences` | Clear all user data | - |
| `--help` / `-h` | Show help message | - |

---

## Exit Codes

| Code | Meaning |
|------|---------|
| `0` | Success |
| `1` | Error (invalid input, connection failure, etc.) |

---

## Troubleshooting

### Connection Issues

**"Failed to connect to Gmail"**
- Check EMAIL_ADDRESS and EMAIL_PASSWORD in `.env`
- Use app password (not regular Gmail password)
- Ensure 2FA is enabled

### API Issues

**"API quota exceeded"**
- Free tier: 1,500 requests/day
- Reduce `--max-emails` value
- Wait for daily reset

### Input Validation

**"Invalid input: max_emails must be positive"**
- Use positive integer: `--max-emails 50`

### Personalization Issues

**"User profile not found"**
- Run `--onboarding` first to set up preferences

**Onboarding cancelled**
- Press Ctrl+C to cancel gracefully
- Run `--onboarding` again to restart

---

## Scheduling

### Linux/macOS (cron)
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

## Tips

1. **Start with dry-run** - Verify credentials with `--dry-run` first
2. **Use verbose for debugging** - Add `--verbose` when troubleshooting
3. **Limit emails initially** - Use `--max-emails 10` to avoid quota issues
4. **Set up preferences early** - Run `--onboarding` before processing many emails
5. **Incremental processing** - System tracks last check time automatically
