---
name: create-issue
description: Document a bug or feature request as a well-structured issue ticket
user-invocable: true
argument-hint: title="<issue title>" type="<bug/feature/enhancement>" [priority="<high/medium/low>"] [context="<text>"]
---

You are entering ISSUE CAPTURE mode. Document an issue for future work.

INPUTS:
- Title: {{title}}
- Type: {{type}}
- Priority: {{priority}}
- Discovery Context: {{context}}

Create a well-structured ticket for: {{title}}

Structure your response as:

## Issue: {{title}}

### Type
{{type}}

### Priority
{{priority}}

### Description
[Clear explanation of the issue: {{title}}]

### Context
[How was this discovered: {{context}}]
[What were you working on when you found this?]

### Relevant Code
[File paths and line numbers, code snippets if helpful]

### Steps to Reproduce
[If applicable, how to trigger this issue]

### Expected vs Actual Behavior
[What should happen vs what does happen]

### Suggested Solution
[Initial thoughts on how to fix, if any]

### Acceptance Criteria
[How do we know this is resolved?]

### Labels
[Suggested labels based on {{type}} and {{priority}}]

---

## Copy-Paste for Issue Tracker

### GitHub Format
```markdown
## Description
[description]

## Reproduction Steps
[steps]

## Expected Behavior
[expected]

## Actual Behavior
[actual]

## Additional Context
[context]
```

### Linear/Jira Format