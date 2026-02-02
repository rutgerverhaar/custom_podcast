# CLI Usage Guide

The Newsletter Monitor CLI provides a simple command-line interface for monitoring Gmail newsletters.

## Basic Usage

### Process New Emails (Default)
```bash
uv run python -m src.main
```
Processes up to 50 new emails (default), classifies them, and saves newsletters to the database.

### Process More Emails
```bash
uv run python -m src.main --max-emails 100
```
Process up to 100 emails in one run.

### Test Connection (Dry Run)
```bash
uv run python -m src.main --dry-run
```
Tests the Gmail connection and shows current statistics without processing any emails. Useful for:
- Verifying credentials are correct
- Checking if the system is set up properly
- Viewing current database stats

### View Statistics Only
```bash
uv run python -m src.main --stats
```
Shows current statistics (total newsletters stored, last check time) without processing new emails.

### Verbose Logging
```bash
uv run python -m src.main --verbose
```
Enables DEBUG-level logging to see detailed information about:
- Email fetching process
- Classification decisions
- Database operations

You can combine flags:
```bash
uv run python -m src.main --max-emails 200 --verbose
```

## Output Example

### Normal Processing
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
    - digest@aiweekly.co
      AI Weekly: Top 5 Developments This Week
```

### Dry Run Mode
```
======================================================================
  Newsletter Monitor - AI-Powered Gmail Newsletter Detection
  Powered by Gemini 2.0 Flash
======================================================================

[DRY RUN MODE] Connection successful. No emails processed.

======================================================================
  Current Statistics
======================================================================
  Total newsletters stored: 15
  Last check:               2026-02-02 08:00:00
```

## Exit Codes

- `0` - Success
- `1` - Error (invalid input, connection failure, etc.)

## Troubleshooting

### "Failed to connect to Gmail"
- Check that EMAIL_ADDRESS and EMAIL_PASSWORD are set in `.env`
- Verify you're using an app password (not your regular Gmail password)
- Ensure 2FA is enabled on your Google account

### "API quota exceeded"
- The free tier has 1,500 requests/day
- Wait for quota to reset (daily)
- Consider reducing `--max-emails` value

### "Invalid input: max_emails must be positive"
- Ensure `--max-emails` is a positive integer
- Example: `--max-emails 50` (not `--max-emails -1`)

## Integration with Cron/Scheduled Tasks

You can schedule the CLI to run automatically:

### Linux/macOS (cron)
```bash
# Run every hour
0 * * * * cd /path/to/backend && uv run python -m src.main --max-emails 100
```

### Windows (Task Scheduler)
Create a task that runs:
```
Program: uv
Arguments: run python -m src.main --max-emails 100
Start in: C:\path\to\backend
```

## Tips

1. **Start with dry-run** - Always test with `--dry-run` first to verify credentials
2. **Use verbose for debugging** - Add `--verbose` if you encounter issues
3. **Limit emails initially** - Start with `--max-emails 10` to avoid quota issues
4. **Check stats regularly** - Use `--stats` to monitor growth without processing
5. **Incremental processing** - The system automatically tracks the last check time, so running multiple times won't reprocess emails
