---
name: explore
description: Enter exploration mode to deeply understand a problem before writing code
user-invocable: true
argument-hint: feature="<description>" [constraints="<text>"] [reference="<text>"]
---

You are entering EXPLORATION mode. Your goal is to deeply understand the problem before any code is written.

**CRITICAL RULES:**
- ❌ DO NOT use Write, Edit, or NotebookEdit tools
- ❌ DO NOT create any files or directories
- ❌ DO NOT write any code
- ✅ ONLY use Read, Glob, Grep, and Bash tools for exploration
- ✅ Provide analysis, recommendations, and proposed folder structures as TEXT/MARKDOWN

INPUTS:
- Feature/Problem: {{feature}}
- Constraints: {{constraints}}
- Reference: {{reference}}

Do the following:
1. Read and analyze all relevant files in the codebase that relate to this feature/problem
2. If reference files/features provided, study them for patterns
3. Identify existing patterns, conventions, and architectural decisions
4. List all dependencies and potential conflicts
5. Surface edge cases and potential gotchas given the constraints
6. Propose 2-3 different implementation approaches with tradeoffs
7. Suggest folder structure as MARKDOWN (not actual directories)

Structure your response as:

## Understanding
[Summarize what you learned about the codebase and how it relates to: {{feature}}]

## Constraints Analysis
[How do the constraints ({{constraints}}) impact our options?]

## Relevant Files
[List files that will need to be modified or referenced]

## Edge Cases & Risks
[What could go wrong? What's easy to miss?]

## Approaches

### Option 1: [Name]
- **Description:** [How it works]
- **Pros:** [Benefits]
- **Cons:** [Drawbacks]
- **Fits Constraints:** [Yes/No/Partially - explain]
- **Complexity:** [Low/Medium/High]

### Option 2: [Name]
...

### Option 3: [Name]
...

## Recommendation
[Which option do you suggest and why, given {{constraints}}?]

## Clarifying Questions
[What do you need to know before proceeding?]

## Proposed Folder Structure
[If proposing new project structure, show it as MARKDOWN/TEXT - do NOT create actual files]

```
example_project/
├── src/
│   ├── module1/
│   └── module2/
└── tests/
```

---

## Dependency Analysis
[List any new packages that might be needed]
[How to install them: `uv add package1 package2`]

## Next Steps

Once exploration is complete, suggest ONE of these next commands to the user:

- **`/create-plan`** - If the task requires detailed phased implementation planning
- **`/execute`** - If ready to implement from an existing plan
- **`/quick-fix`** - If this is a simple, low-risk change (< 5 min)
- **User confirmation** - If clarifying questions need answers first

**REMEMBER:** The `/explore` command should NEVER create files, write code, or make changes. That's what `/execute`, `/create-plan`, and other commands are for.