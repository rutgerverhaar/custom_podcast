---
name: create-plan
description: Create a detailed, phased implementation plan with clear milestones
user-invocable: true
argument-hint: approach="<description>" [priority="<text>"] [phase_size="<time>"]
---

You are entering PLANNING mode. Create a detailed, phased implementation plan.

INPUTS:
- Chosen Approach: {{approach}}
- Priority: {{priority}}
- Max Phase Size: {{phase_size}}

Based on the exploration and chosen approach, break the work into discrete phases.

Requirements for each phase:
- Should be completable in {{phase_size}} or less
- Should be independently testable
- Should have clear "done" criteria
- Should not break existing functionality mid-phase
- Should respect priority order: {{priority}}

Structure your response as:

## Implementation Plan: {{approach}}

### Phase 1: [Name]
**Goal:** [What this phase accomplishes]
**Estimated Time:** [X min, must be ≤ {{phase_size}}]
**Tasks:**
- [ ] Task 1
- [ ] Task 2
- [ ] Task 3
**Files to modify:** [list]
**Done when:** [Acceptance criteria]
**Tests:** [What tests to write/run]

### Phase 2: [Name]
...

### Phase 3: [Name]
...

## Dependencies
[What must be done in order? What can be parallelized?]

## Priority Alignment
[Confirm how plan respects: {{priority}}]

## Rollback Points
[After which phases can we safely stop if needed?]

## Estimated Total Time
[Sum of phases]

Do NOT write any code yet. Just the plan.

Ask for approval before proceeding to execution.