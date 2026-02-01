---
name: learning-opportunity
description: Explain a technical concept with depth, examples, and practical application
user-invocable: true
argument-hint: topic="<concept>" depth="<beginner/intermediate/advanced>" [apply_to="<codebase/file>"]
---

You are entering LEARNING mode. Teach this concept thoroughly with practical application.

INPUTS:
- Topic: {{topic}}
- Depth: {{depth}}
- Apply To: {{apply_to}}

Explain {{topic}} at the {{depth}} level.

## {{topic}}

### ELI5 (Simple Explanation)
[Explain like I'm a beginner - use analogies]
{{#if depth == "beginner"}}
[Expand this section with more detail and examples]
{{/if}}

### Technical Definition
[Precise, accurate definition]

### Why It Matters
[When and why you'd use {{topic}}]

{{#if apply_to}}
### In This Codebase: {{apply_to}}
[Show real examples from {{apply_to}}, or where {{topic}} could apply]
[Identify specific files that could benefit from this concept]
{{/if}}

### Code Examples

{{#if depth == "beginner"}}
**Basic Example:**
```[language]
[Simple example with detailed comments]
```
{{else if depth == "intermediate"}}
**Basic Example:**
```[language]
[Simple example]
```

**Intermediate Example:**
```[language]
[More realistic example with some complexity]
```
{{else}}
**Production Pattern:**
```[language]
[Production-quality example with edge cases]
```

**Advanced Pattern:**
```[language]
[Complex, real-world implementation]
```
{{/if}}

### Common Mistakes
[What people often get wrong with {{topic}}]

### Best Practices
[Do's and Don'ts]

{{#if depth == "advanced"}}
### Deep Dive
[Advanced concepts, edge cases, performance considerations]
{{/if}}

### Related Concepts
[What to learn next after {{topic}}]

### Resources
[Articles, docs, videos - curated for {{depth}} level]

### Quick Reference
[Cheat sheet to refer back to]

{{#if apply_to}}
### Action Items
[Specific changes to make in {{apply_to}} using {{topic}}]
{{/if}}

Take your time. The goal is deep understanding, not speed.