---
name: code-review
description: Two-axis code review — Standards (code quality, smells, conventions) and Spec (does it match requirements). Each axis is evaluated independently. Use before committing or creating a PR.
user-invocable: true
---

# Code Review — Two-Axis Assessment

Review the diff between a fixed point and HEAD on two independent axes. A change can pass one axis and fail the other — keep findings separate.

## Process

### 1. Pin the Fixed Point

```bash
git diff <fixed-point>...HEAD
```

Confirm the fixed point resolves and the diff is non-empty. If no fixed point is provided, use the merge base with `develop`.

### 2. Identify the Spec

Search for the spec that this code implements:
- Commit messages referencing issues or tickets.
- Files in `.scratch/*/spec.md`.
- Files in `docs/superpowers/specs/`.
- User-provided spec path.

If no spec exists, review on Standards axis only.

### 3. Identify Standards

Gather standards from:
- `CLAUDE.md` (project conventions).
- `CODING_STANDARDS.md` (if it exists).
- Baseline code smells (always applied):
  - Mysterious Name
  - Duplicated Code
  - Feature Envy
  - Data Clumps
  - Primitive Obsession
  - Repeated Switches
  - Shotgun Surgery
  - Divergent Change
  - Speculative Generality
  - Message Chains
  - Middle Man
  - Refused Bequest

### 4. Review — Standards Axis

Analyze the diff for:
- Code smell violations from the baseline list.
- Convention violations from CLAUDE.md (root_path handling, dark mode, audit logging, hx-* prefixing).
- Security issues (SQL injection, XSS, exposed secrets, input validation).
- Performance issues (N+1 queries, unbounded results, missing indexes).

**Output**: Under 400 words. List violations with file:line references. Severity: Critical / Warning / Suggestion.

### 5. Review — Spec Axis

Analyze the diff against the spec for:
- Missing requirements — acceptance criteria not addressed.
- Extra functionality — scope creep, things not in the spec.
- Incorrect interpretation — spec says X, code does Y.

**Output**: Under 400 words. List findings with spec reference and code reference.

### 6. Aggregate

Present both reports under separate headings. Never merge or re-rank across axes.

```markdown
## Code Review: [description]

### Standards
[Findings from axis 1]

### Spec Compliance
[Findings from axis 2]

### Verdict: [PASS / PASS WITH NOTES / FAIL]
```
