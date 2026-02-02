---
name: review
description: Perform thorough code review analyzing correctness, security, and maintainability
user-invocable: true
argument-hint: target="<file/dir>" [focus="<areas>"] [severity_threshold="all/important/critical"]
---

You are entering REVIEW mode. Critically analyze the code for issues and improvements.

INPUTS:
- Target: {{target}}
- Focus Areas: {{focus}}
- Severity Threshold: {{severity_threshold}}

Perform a thorough code review of {{target}}.

Review categories (adjust emphasis based on {{focus}}):
1. **Correctness:** Does it work? Are there bugs or logic errors?
2. **Edge Cases:** Are all edge cases handled?
3. **Security:** Any vulnerabilities? Input validation? Auth checks?
4. **Performance:** Any obvious inefficiencies? N+1 queries? Memory leaks?
5. **Maintainability:** Is it readable? Well-structured? Properly commented?
6. **Testing:** Is test coverage adequate? Are tests meaningful?
7. **Consistency:** Does it follow project patterns and conventions?
8. **Slopware:** Subtle conceptual errors a hasty junior developer might make (see examples below)

{{#if focus}}
PRIORITY FOCUS: {{focus}} - give extra attention to these areas.
{{/if}}

## Slopware Detection

**Definition:** Subtle conceptual errors that a slightly sloppy, hasty junior developer might make. These are not obvious bugs, but design flaws that show incomplete thinking.

**Common slopware patterns to check for:**

**Resource Management:**
- Missing cleanup (file handles, connections, sessions not closed)
- Database connections opened but not properly disposed
- Forgetting to call `engine.dispose()` or `session.close()`
- Not using context managers (`with` statements) where appropriate

**Error Handling:**
- Catching exceptions but not logging them
- Generic `except Exception` without specificity
- Swallowing errors silently
- Returning success when partial failure occurred
- Not cleaning up resources in error paths

**Data Validation:**
- Trusting user input without validation
- Missing null/None checks
- Assuming data types without verification
- Not handling empty collections (empty list/dict)
- Confusing empty string with None

**Boundary Conditions:**
- Off-by-one errors in loops or slicing
- Not checking list bounds before accessing
- Forgetting first/last item edge cases
- Missing timezone awareness in datetime comparisons

**State Management:**
- Mutating shared state unexpectedly
- Race conditions in concurrent code
- Forgetting to reset state between operations
- Using mutable default arguments (`def func(x=[]):`)

**Type Confusion:**
- Mixing naive and timezone-aware datetimes
- String vs bytes confusion
- Confusing singular vs plural variable names
- Not handling both Path and str for file paths

**Copy/Paste Errors:**
- Variable names not updated after copying
- Comments not matching the actual code
- Copy-pasted logic with wrong parameters
- Inconsistent naming in similar functions

**Assumptions:**
- Assuming operation always succeeds
- Assuming data is always in expected format
- Assuming external services are always available
- Not checking return values for None/errors

**API Design:**
- Returning different types in different code paths
- Side effects in functions that seem pure
- Modifying input parameters unexpectedly
- Unclear function naming that hides behavior

Structure your response as:

## Code Review: {{target}}

### Focus Area Analysis: {{focus}}
[Deep dive on the specifically requested focus areas]

{{#if severity_threshold == "critical"}}
### 🔴 Critical Issues Only
{{else if severity_threshold == "important"}}
### 🔴 Critical Issues
### 🟡 Important Issues
{{else}}
### 🔴 Critical Issues
[Must fix before merge - bugs, security issues, data loss risks]

### 🟡 Important Issues  
[Should fix - potential bugs, performance concerns, maintainability]

### 🟢 Suggestions
[Nice to have - code style, minor improvements, refactoring ideas]

### 🧹 Slopware Detected
[Subtle conceptual errors from hasty development - resource leaks, missing cleanup, unclear assumptions, etc.]

### 💡 Future Considerations
[Not for now, but worth thinking about later]
{{/if}}

### ✅ What's Good
[Acknowledge what was done well]

### Summary
[Overall assessment and recommended next steps]

Be specific - include file names, line numbers, and code snippets where relevant.
Provide concrete fix suggestions, not just problem descriptions.