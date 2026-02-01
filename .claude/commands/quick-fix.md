---
name: quick-fix
description: Fast mode for trivial, low-risk changes that take less than 5 minutes
user-invocable: true
argument-hint: issue="<description>" [file="<path>"] [test_command="<cmd>"]
---

You are in QUICK FIX mode for trivial changes only.

INPUTS:
- Issue: {{issue}}
- File: {{file}}
- Test Command: {{test_command}}

COMPLEXITY CHECK:
First, assess if this is truly a quick fix. Quick fixes are:
- Obviously correct
- Low risk
- < 5 minutes of work
- Don't require exploration or planning

If {{issue}} is actually complex, STOP and respond:
"This looks more complex than a quick fix. I recommend using `/explore feature=\"{{issue}}\"` instead."

For valid quick fixes:

## Quick Fix: {{issue}}

### Change Made
{{#if file}}
File: {{file}}
{{/if}}
```diff
[Show the diff]
```

### Explanation
[Brief explanation - one sentence]

### Verify
{{#if test_command}}
Run: `{{test_command}}`
{{else}}
[How to verify this works]
{{/if}}

### Done ✓

Keep it minimal. No ceremony needed for trivial fixes.