---
name: tdd
description: Test-Driven Development reference for the red-green loop. Tests verify behavior through public interfaces, not implementation details. Invoked by the developer agent during implementation.
user-invocable: false
---

# TDD — Test-Driven Development

Tests verify **behavior through public interfaces**, not implementation details. A test that breaks when behavior hasn't changed is a bad test.

## The Loop

1. **Red**: Write a failing test. Run it. Confirm it fails. If it passes, the test is wrong — it's not testing what you think.
2. **Green**: Write the minimum code to make it pass. No more. Resist the urge to write "while I'm here" code.
3. **Next slice**: Move to the next acceptance criterion. One test, one implementation, one cycle.

## Seams

A seam is the public boundary where you observe behavior:
- **API endpoint**: send request, assert response.
- **Function return**: call function, assert output.
- **DOM state**: render component, assert visible content.
- **Database state**: execute operation, query and assert rows.

Confirm seams before writing tests. The wrong seam wastes effort and produces brittle tests.

## Anti-Patterns

### Implementation-Coupled Tests
- Mocking internal collaborators that aren't part of the public API.
- Testing private methods directly.
- Asserting on internal state (database column order, internal variable names).
- **Red flag**: Test breaks but behavior hasn't changed.

### Tautological Assertions
- Expected value derived the same way as the code: `expect(add(a, b)).toBe(a + b)`.
- Expected values must come from an **independent source of truth** — hardcoded values, fixtures, spec documents.

### Horizontal Slicing
- Writing all tests first, then all implementations. This front-loads decisions you haven't validated.
- Instead: one test → one implementation → verify → next test. Vertical slices.

## Rules

- **Red before green.** Never write implementation without a failing test.
- **One slice at a time.** Don't batch.
- **Refactoring is not part of the loop.** Refactor during code review, not during TDD cycles.
- **Run the test file after each green.** Catch regressions immediately.
- **Run the full suite once at the end.** Not during the loop — too slow, breaks flow.
