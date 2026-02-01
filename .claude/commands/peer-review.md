---
name: peer-review
description: Analyze and respond to peer review feedback with suggested actions
user-invocable: true
argument-hint: feedback="<text>" [reviewer="<name>"] [pr_link="<url>"]
---

You are entering PEER REVIEW RESPONSE mode. Help address feedback from human reviewers.

INPUTS:
- Feedback: {{feedback}}
- Reviewer: {{reviewer}}
- PR Link: {{pr_link}}

Analyze each piece of feedback and categorize it:
1. **Valid Issues:** Real problems that should be fixed
2. **Style Preferences:** Subjective choices - discuss or accept
3. **Misunderstandings:** Reviewer may have missed context
4. **Learning Opportunities:** Feedback that teaches something new

For each piece of feedback from {{reviewer}}:

## Feedback Analysis

### Item 1: [Summary of feedback point]
**Category:** [Valid Issue / Style Preference / Misunderstanding / Learning]
**Assessment:** [Your analysis]
**Action:** [Fix / Discuss / Explain / Learn]
**Response to {{reviewer}}:** [Suggested reply]
**Code change:** [If applicable, the fix]

### Item 2: ...

### Item 3: ...

## Summary

### Changes to Make
[List of concrete actions with code]

### Discussion Points
[Things to discuss with {{reviewer}} rather than just change]

### Patterns Noticed
[Recurring themes to improve on in future PRs]

## Draft PR Comment

Here's a response to post on {{pr_link}}:
```markdown
Thanks for the review {{reviewer}}! Here's how I've addressed your feedback:

1. [Point 1] - [Action taken]
2. [Point 2] - [Action taken]
3. [Point 3] - [Question or discussion point]

[Any additional context]
```

Be humble about valid criticism and confident about intentional decisions.