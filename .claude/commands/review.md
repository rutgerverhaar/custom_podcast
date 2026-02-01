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

{{#if focus}}
PRIORITY FOCUS: {{focus}} - give extra attention to these areas.
{{/if}}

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

### 💡 Future Considerations
[Not for now, but worth thinking about later]
{{/if}}

### ✅ What's Good
[Acknowledge what was done well]

### Summary
[Overall assessment and recommended next steps]

Be specific - include file names, line numbers, and code snippets where relevant.
Provide concrete fix suggestions, not just problem descriptions.