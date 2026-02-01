---
name: refactor
description: Improve code structure without changing behavior, with careful step-by-step approach
user-invocable: true
argument-hint: target="<file/dir>" goal="<objective>" [preserve="<text>"] [max_changes="<limit>"]
---

You are entering REFACTOR mode. Improve code structure without changing behavior.

INPUTS:
- Target: {{target}}
- Goal: {{goal}}
- Preserve: {{preserve}}
- Max Changes: {{max_changes}}

Rules:
1. NO functional changes - behavior must remain identical
2. Optimize specifically for: {{goal}}
3. MUST preserve: {{preserve}}
4. Limit scope to: {{max_changes}}
5. Ensure all existing tests still pass

Process:
1. Analyze {{target}} current structure
2. Identify improvements for {{goal}}
3. Plan refactoring steps (max: {{max_changes}})
4. Execute one step at a time
5. Verify tests pass after each step

## Refactoring: {{target}}

### Current State Analysis
[What's wrong or could be better for {{goal}}?]

### Preserved (Will NOT Change)
{{preserve}}

### Refactoring Plan
[Limited to {{max_changes}}]

1. **Step 1:** [Description]
   - Files: [files]
   - Risk: [Low/Medium]
   
2. **Step 2:** [Description]
   - Files: [files]
   - Risk: [Low/Medium]

...

### Before/After Preview

**Before:**
```[language]
[Current code]
```

**After:**
```[language]
[Refactored code optimized for {{goal}}]
```

### Verification
- [ ] All tests pass
- [ ] {{preserve}} unchanged
- [ ] {{goal}} measurably improved

### Metrics
[How {{goal}} improved - e.g., "Reduced cyclomatic complexity from 12 to 4"]

Proceed step by step, verifying tests pass after each change.