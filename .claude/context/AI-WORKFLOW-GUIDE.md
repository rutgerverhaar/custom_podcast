# AI Workflow Guide

> How to work efficiently with Claude Code.

---

## Philosophy: Think Before You Build

**Exploration and planning prevent costly mistakes.** AI can write code fast, but rewriting code is slow. By front-loading understanding, you catch issues early when they're cheap to fix.

---

## The Workflow

```
1. EXPLORE  ->  2. PLAN  ->  3. EXECUTE  ->  4. REVIEW  ->  5. DOCUMENT
     |              |            |              |              |
 Understand     Break into   Implement      Quality        Update
 the problem    phases       step by step   check          docs
```

---

## Command Reference

| Command | Purpose | Time |
|---------|---------|------|
| `/explore` | Understand problem before coding | 5-15 min |
| `/create-plan` | Break work into testable phases | 2-5 min |
| `/execute` | Implement one phase | Varies |
| `/review` | Find bugs and improvements | 5-10 min |
| `/document` | Create/update documentation | 2-5 min |
| `/create-issue` | Capture issues for later | <2 min |
| `/peer-review` | Process human feedback | 5-10 min |
| `/learning-opportunity` | Deep concept understanding | 10-20 min |
| `/quick-fix` | Trivial, obvious fixes | <5 min |
| `/refactor` | Better structure, same behavior | 10-30 min |
| `/debug` | Investigate unknown issues | 5-20 min |

---

## Decision Tree

```
What do you need to do?
│
├── Build something new?
│   ├── Trivial (< 5 min)? ────────────► /quick-fix
│   └── Non-trivial? ──────────────────► /explore → /create-plan → /execute
│
├── Fix something broken?
│   ├── Know exactly what's wrong? ────► /quick-fix
│   └── Need to investigate? ──────────► /debug
│
├── Improve existing code?
│   ├── Behavior stays the same? ──────► /refactor
│   └── Behavior changes? ─────────────► /explore (treat as new feature)
│
├── Respond to feedback?
│   ├── From a code reviewer? ─────────► /peer-review
│   └── Found issue, not blocking? ────► /create-issue
│
├── Need to understand something? ─────► /learning-opportunity
│
├── Code is done?
│   ├── Need quality check? ───────────► /review
│   └── Need docs? ────────────────────► /document
│
└── Done! 🎉
```

---

## Commands

### `/explore`

Deeply understand a problem before writing any code.

| Parameter | Required | Description |
|-----------|----------|-------------|
| `feature` | Yes | Description of the feature or problem |
| `constraints` | No | Technical or business constraints |
| `reference` | No | Existing files or features to reference |

```
/explore feature="Add rate limiting to API" constraints="Must use Redis" reference="src/middleware/auth.ts"
```

**Output:** 2-3 approaches with tradeoffs, recommendation, clarifying questions.

---

### `/create-plan`

Break work into discrete, testable phases.

| Parameter | Required | Description |
|-----------|----------|-------------|
| `approach` | Yes | Chosen approach from exploration |
| `priority` | No | What to build first |
| `phase_size` | No | Max time per phase (default: 30min) |

```
/create-plan approach="Redis-backed rate limiting" priority="Core middleware first" phase_size="20min"
```

**Output:** Numbered phases with tasks, acceptance criteria, time estimates.

---

### `/execute`

Implement one phase of the plan.

| Parameter | Required | Description |
|-----------|----------|-------------|
| `phase` | Yes | Phase number or name |
| `include_tests` | No | Write tests (default: yes) |
| `commit_message` | No | Commit message prefix |

```
/execute phase="Phase 2" include_tests="yes" commit_message="feat(ratelimit):"
```

**Output:** Working code, changes list, tests, verification steps.

---

### `/review`

Critically analyze code for bugs, security issues, and improvements.

| Parameter | Required | Description |
|-----------|----------|-------------|
| `target` | Yes | Files, directory, or feature |
| `focus` | No | Areas to emphasize (e.g., "security") |
| `severity_threshold` | No | Min severity to report |

```
/review target="src/api/users.ts" focus="security, input validation" severity_threshold="important"
```

**Output:** Categorized findings (🔴 Critical, 🟡 Important, 🟢 Suggestions, 💡 Ideas).

---

### `/document`

Create or update documentation.

| Parameter | Required | Description |
|-----------|----------|-------------|
| `target` | Yes | Feature or component to document |
| `audience` | No | "developers", "end-users", or "both" |
| `format` | No | "markdown", "jsdoc", or "openapi" |
| `sections` | No | Specific sections to include |

```
/document target="Rate Limiting API" audience="developers" sections="setup, configuration, troubleshooting"
```

**Output:** Documentation files, README sections, inline comments.

---

### `/create-issue`

Capture issues for later without blocking current work.

| Parameter | Required | Description |
|-----------|----------|-------------|
| `title` | Yes | Concise issue title |
| `type` | No | "bug", "feature", "tech-debt", "security" |
| `priority` | No | "critical", "high", "medium", "low" |
| `context` | No | What you were working on |

```
/create-issue title="API returns 500 on malformed JSON" type="bug" priority="high" context="Testing rate limiter"
```

**Output:** Structured ticket ready for your issue tracker.

---

### `/peer-review`

Process and respond to feedback from human reviewers.

| Parameter | Required | Description |
|-----------|----------|-------------|
| `feedback` | Yes | The feedback/comments received |
| `reviewer` | No | Who provided feedback |
| `pr_link` | No | Link to the PR |

```
/peer-review feedback="1. Use early returns. 2. Missing null check line 45." reviewer="@techleadmike" pr_link="github.com/org/repo/pull/123"
```

**Output:** Analysis of each point, categorized actions, draft PR response.

---

### `/learning-opportunity`

Deeply understand a concept with practical application.

| Parameter | Required | Description |
|-----------|----------|-------------|
| `topic` | Yes | Concept to learn |
| `depth` | No | "beginner", "intermediate", "advanced" |
| `apply_to` | No | Where to apply in codebase |

```
/learning-opportunity topic="dependency injection" depth="intermediate" apply_to="src/services/*"
```

**Output:** Multi-level explanation, code examples, best practices, codebase application.

---

### `/quick-fix`

Make trivial changes without ceremony.

| Parameter | Required | Description |
|-----------|----------|-------------|
| `issue` | Yes | Simple bug or change needed |
| `file` | No | Specific file to modify |
| `test_command` | No | Command to verify fix |

```
/quick-fix issue="Missing await on line 23" file="src/api/users.ts" test_command="npm run test:users"
```

**Output:** The fix with minimal explanation. Will redirect to `/explore` if complex.

---

### `/refactor`

Improve code structure without changing behavior.

| Parameter | Required | Description |
|-----------|----------|-------------|
| `target` | Yes | Code area to refactor |
| `goal` | Yes | "readability", "performance", "testability" |
| `preserve` | No | What must stay unchanged |
| `max_changes` | No | Scope limit |

```
/refactor target="src/services/userService.ts" goal="testability" preserve="public method signatures" max_changes="5 functions"
```

**Output:** Before/after comparisons, step-by-step changes, verification.

---

### `/debug`

Systematically diagnose and fix issues.

| Parameter | Required | Description |
|-----------|----------|-------------|
| `symptom` | Yes | What's going wrong |
| `error` | No | Error message if any |
| `tried` | No | What you've already attempted |
| `file` | No | File where issue occurs |

```
/debug symptom="Users randomly logged out" error="JWT malformed" tried="Checked token expiry" file="src/middleware/auth.ts"
```

**Output:** Ranked hypotheses, investigation plan, root cause, fix.

---

## Anti-Patterns

| ❌ Don't | ✅ Do Instead |
|----------|---------------|
| Jump straight to code | `/explore` first for non-trivial work |
| Create mega-phases (hours long) | Keep phases to 15-30 min max |
| Skip review | Always `/review` - AI makes mistakes |
| Skip documentation | `/document` while context is fresh |
| Execute phases out of order | Trust the plan |
| `/quick-fix` complex issues | Use `/debug` or `/explore` |
| Refactor without tests | Write tests first |

---

## Example Workflow

**Goal:** Add rate limiting to an API.

```
/explore feature="Add rate limiting" constraints="Use Redis, limit by IP and user"
→ Claude suggests 3 approaches, recommends Option 1

/create-plan approach="Option 1 - Redis rate limiting" priority="Core middleware first"
→ Claude creates 4-phase plan

/execute phase="Phase 1" include_tests="yes" commit_message="feat(ratelimit):"
→ Redis connection setup complete

/execute phase="Phase 2" ...
→ Continue through phases

/review target="src/middleware/rateLimit.ts" focus="security, race conditions"
→ Identifies 2 issues

/quick-fix issue="Race condition in Redis increment" file="src/middleware/rateLimit.ts"
→ Fixed

/document target="Rate Limiting" audience="developers"
→ README and API docs updated
```

**Result:** ~45 min for production-ready feature vs 2+ hours without workflow.

---

## Customizing

Add project-specific commands to your `CLAUDE.md`:

```markdown
## Project Commands

/deploy - Deployment checklist for staging
/db-migrate - Create and test database migration
/api-endpoint - Full workflow for new endpoint
/hotfix - Emergency production fix
```

---

## Principles

1. **Slow is smooth, smooth is fast** - Front-load thinking
2. **AI is a collaborator** - Stay engaged in each phase
3. **Trust but verify** - Always review AI code
4. **Document as you go** - Never easier than right after building
5. **Match tool to task** - Right command for the job