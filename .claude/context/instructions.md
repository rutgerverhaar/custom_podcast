# Coding Guidelines & Constraints

## Package Management

**Always use `uv` for Python dependencies. Never use pip, conda, or poetry.**

```bash
uv add <package>       # Install dependency
uv run <command>       # Run with UV environment
uv sync                # Sync all dependencies
```

---

## Operational Protocol

- **Fixes:** Provide direct code snippets; minimize prose
- **Dependencies:** Solve conflicts systematically. Prefer modern/maintained alternatives
- **Workflow:** Incremental testing (test each phase as you build)
- **Scope:** Follow project requirements. No rewrites, no over-engineering

---

## Coding Principles (Signal-to-Noise)

### Paradigm
- **Functional > Imperative:** Use `map`, `filter`, `reduce`, and comprehensions
- **Example:**
  ```python
  # Good: Functional
  active_users = [u for u in users if u.is_active]

  # Avoid: Imperative
  active_users = []
  for u in users:
      if u.is_active:
          active_users.append(u)
  ```

### Modularity
- **5-10 line pure functions:** Compose complex logic from simple units
- **Example:**
  ```python
  # Good: Small, composable functions
  def is_newsletter(email): return 'newsletter' in email.sender
  def get_newsletters(emails): return filter(is_newsletter, emails)

  # Avoid: Monolithic functions
  def process_emails(emails):
      # 50 lines of mixed logic...
  ```

### Data Structures & Big O
- **Use `Set` for $O(1)$ lookup, `Dict` for $O(1)$ access**
- **Avoid nested loops ($O(n^2)$)**
- **Example:**
  ```python
  # Good: O(n) with set lookup
  seen = set(message_ids)
  new_emails = [e for e in emails if e.id not in seen]

  # Avoid: O(n²) nested loop
  new_emails = [e for e in emails if e.id not in [m.id for m in messages]]
  ```

### Efficiency
- **Use Generators/Streams for memory-safe data handling**
- **Example:**
  ```python
  # Good: Generator (memory efficient)
  def read_large_file(path):
      with open(path) as f:
          for line in f:
              yield line.strip()

  # Avoid: Load entire file into memory
  def read_large_file(path):
      with open(path) as f:
          return f.readlines()
  ```

### DRY (Don't Repeat Yourself)
- **Rule of Three:** Extract to function after third repetition
- **Use standard libraries:** Never reinvent wheels (use `itertools`, `functools`, etc.)

---

## Concurrency & Robustness

### Async/Await
- **Use for I/O-bound tasks** (API calls, file ops, database queries)
- **Keep event loop clean** - don't block with CPU-intensive work
- **Example:**
  ```python
  # Good: Async for I/O
  async def fetch_emails(client):
      emails = await client.get_emails()
      return emails

  # Avoid: Blocking I/O in async
  async def fetch_emails(client):
      emails = client.get_emails_sync()  # Blocks event loop!
      return emails
  ```

### Parallelism
- **Use `multiprocessing` only for CPU-bound tasks**
- **Don't use for I/O** (async is better)

### Error Handling
- **Use EAFP (Easier to Ask for Forgiveness than Permission)**
- **Use `loguru` or `logging`, not `print`**
- **Example:**
  ```python
  # Good: EAFP
  try:
      result = process_data(data)
  except ValueError as e:
      logger.error(f"Invalid data: {e}")
      return None

  # Avoid: LBYL (Look Before You Leap)
  if is_valid_data(data):
      result = process_data(data)
  else:
      print("Invalid data")  # Don't use print!
  ```

### Graceful Failure
- **Return `None` or empty containers rather than crashing**
- **Example:**
  ```python
  # Good: Graceful return
  def get_user(user_id):
      try:
          return db.query(User).get(user_id)
      except Exception:
          logger.exception("Failed to get user")
          return None

  # Avoid: Let it crash
  def get_user(user_id):
      return db.query(User).get(user_id)  # Crashes on error
  ```

---

## Housekeeping (Dead Code Elimination)

### Post-Implementation
- **Immediately remove:** Orphaned functions, unused imports, redundant variables
- **Verify Usage:** Ensure every new line has a clear path to execution
- **Refactor:** If a new feature makes an old one obsolete, delete the old logic entirely

### Example
```python
# Before: Unused code
def old_process_email(email):  # ← Not called anywhere, DELETE
    pass

def new_process_email(email):
    return process(email)

# After: Clean
def process_email(email):
    return process(email)
```

---

## Quality Gates

### 1. Readable > Clever
**If a one-liner is cryptic, expand it**

```python
# Cryptic one-liner
result = [f(x) for x in data if g(x) and h(x) or j(x)]

# Better: Readable
def should_process(x):
    return (g(x) and h(x)) or j(x)

result = [f(x) for x in data if should_process(x)]
```

### 2. Decoupled
**Changes to one module must not cascade**

```python
# Good: Decoupled via interface
class EmailClient(Protocol):
    def get_emails(self): ...

class GmailClient:
    def get_emails(self): ...

# Avoid: Tight coupling
class Processor:
    def __init__(self):
        self.client = GmailClient()  # Hard to test/swap
```

### 3. Lazy
**Compute only what is necessary, only when requested**

```python
# Good: Lazy evaluation
@property
def expensive_data(self):
    if not hasattr(self, '_cache'):
        self._cache = compute_expensive_thing()
    return self._cache

# Avoid: Eager computation
def __init__(self):
    self.expensive_data = compute_expensive_thing()  # Always computed
```

### 4. Idiomatic
**Use destructuring and native syntax sugar**

```python
# Good: Idiomatic Python
first, *rest = items
name, age = person
data = {**defaults, **overrides}

# Avoid: Verbose
first = items[0]
rest = items[1:]
name = person[0]
age = person[1]
```

---

## Hard Stops

- ❌ **No premature abstraction** - Don't create interfaces/classes until you have 3+ implementations
- ❌ **No monolithic functions** - Break up functions > 20 lines
- ❌ **No redundant packages** - Check if stdlib has the solution first

---

## Type Hints

**Always use type hints for public APIs:**

```python
# Good: Typed
def save_newsletter(
    message_id: str,
    sender: str,
    received_date: datetime
) -> Optional[Newsletter]:
    ...

# Avoid: Untyped
def save_newsletter(message_id, sender, received_date):
    ...
```

---

## Documentation

**Docstrings for all public functions:**

```python
def process_emails(emails: list[Email]) -> dict:
    """Process emails and return statistics.

    Args:
        emails: List of Email objects to process

    Returns:
        Dict with keys: total_processed, newsletters_found

    Example:
        >>> stats = process_emails(email_list)
        >>> print(stats['newsletters_found'])
    """
    ...
```

---

## Testing

- Write tests for all non-trivial functions
- Use meaningful assertions with messages
- Test edge cases (empty input, None, errors)

```python
# Good test
def test_duplicate_detection():
    repo.save_newsletter(message_id="msg1", ...)
    duplicate = repo.save_newsletter(message_id="msg1", ...)
    assert duplicate is None, "Duplicate should return None"

# Avoid
def test_duplicate():
    repo.save_newsletter(message_id="msg1", ...)
    repo.save_newsletter(message_id="msg1", ...)
    # No assertion!
```
