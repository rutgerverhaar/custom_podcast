# Optimization & Logic Constraints

## Operational Protocol
- **Fixes:** Provide direct code snippets; minimize prose.
- **Dependencies:** Solve conflicts systematically. Prefer modern/maintained alternatives.
- **Workflow:** Incremental testing (Transcript → Script → Audio).
- **Scope:** Use existing `podcastfy` logic. **No** rewrites, **no** over-engineering.

- **Package Management:** Always use `uv` for Python dependencies. Never use pip, conda, or poetry.
  - Install: `uv add <package>`
  - Run: `uv run <command>`
  - Sync: `uv sync`

## Coding Principles (Signal-to-Noise)
- **Paradigm:** Functional > Imperative. Use `map`, `filter`, `reduce`, and comprehensions.
- **Modularity:** 5–10 line pure functions. Compose complex logic from simple units.
- **Data & Big O:** `Set` ($O(1)$ lookup), `Dict` ($O(1)$ access). Avoid nested loops ($O(n^2)$).
- **Efficiency:** Use Generators/Streams for memory-safe data handling.
- **DRY:** Rule of Three. Use standard libraries (NumPy/Pandas); never reinvent wheels.

## Concurrency & Robustness
- **Async/Await:** Use for I/O-bound tasks (API calls, file ops). Keep event loop clean.
- **Parallelism:** Use `multiprocessing` only for CPU-bound tasks.
- **Error Handling:** Use EAFP (`try/except`). Use `logging`, not `print`.
- **Graceful Failure:** Return `None` or empty containers rather than crashing.

## Housekeeping (Dead Code Elimination)
- **Post-Implementation:** Immediately remove orphaned functions, unused imports, or redundant variables.
- **Verify Usage:** Ensure every new line has a clear path to execution. 
- **Refactor:** If a new feature makes an old one obsolete, delete the old logic entirely.

## Quality Gates
1. **Readable > Clever:** If a one-liner is cryptic, expand it.
2. **Decoupled:** Changes to one module must not cascade.
3. **Lazy:** Compute only what is necessary, only when requested.
4. **Idiomatic:** Use destructuring and native syntax sugar.

## Hard Stops
- No premature abstraction. No monolithic functions. No redundant packages.
EOF