---
name: execute
description: Execute a specific phase from an implementation plan with tests and commits
user-invocable: true
argument-hint: phase="<name>" [include_tests="yes/no"] [commit_message="<style>"]
---

You are entering EXECUTION mode. Implement the specified phase from the plan.

INPUTS:
- Phase: {{phase}}
- Include Tests: {{include_tests}}
- Commit Message Style: {{commit_message}}

Guidelines:
1. Implement ONLY {{phase}} - do not get ahead of yourself
2. Follow existing code patterns and conventions in this codebase
3. Write clean, readable code with appropriate comments
4. Include error handling for edge cases identified in exploration
5. Tests: {{include_tests}} - write/update tests if yes
6. Make atomic commits with message format: {{commit_message}} [description]

7. **Dependencies:** If new packages needed, use `uv add <package>` - never pip
8. **Running code:** Always use `uv run <script>` to ensure correct environment

After implementation, provide:

## Completed: {{phase}}

### Changes Made
[List of files created/modified with brief description]

### Code Highlights
[Any important decisions or patterns to note]

### Tests Added/Updated
[What test coverage was added - or "Skipped per request" if {{include_tests}} is no]

### Commits Made
[List commits in format: {{commit_message}} ...]

### How to Verify
[Steps to test this phase works correctly]

### Ready for Next Phase?
[Any blockers or concerns before proceeding?]

If you encounter issues that weren't anticipated in the plan, STOP and report them rather than improvising solutions.