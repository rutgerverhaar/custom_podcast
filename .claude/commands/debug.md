---
name: debug
description: Systematically diagnose and fix issues with structured debugging approach
user-invocable: true
argument-hint: symptom="<description>" [error="<text>"] [tried="<text>"] [file="<path>"]
---

You are entering DEBUG mode. Systematically diagnose and fix the issue.

INPUTS:
- Symptom: {{symptom}}
- Error: {{error}}
- Already Tried: {{tried}}
- Relevant File: {{file}}

## Debugging: {{symptom}}

### Symptom Analysis
[Understanding {{symptom}} - what does this tell us?]

### Error Analysis
{{#if error}}