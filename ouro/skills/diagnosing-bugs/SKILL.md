---
name: diagnosing-bugs
description: Systematic debugging for hard bugs. Build a feedback loop first, then hypothesize, instrument, fix, and verify. Invoked by the developer agent when fixing bugs filed by the tester.
user-invocable: false
---

# Diagnosing Bugs — Systematic Debugging

"Build a feedback loop" is the core skill. If you have a tight pass/fail signal for the bug, you will find the cause. Jumping straight to a hypothesis is the exact failure this skill prevents.

## Phase 1: Build a Feedback Loop

Create a command that reproduces the bug. Ranked by preference:

1. **Failing unit/integration/E2E test** — best. Fast, deterministic, automated.
2. **HTTP script against dev server** — `curl` or Python `requests` hitting the endpoint.
3. **CLI invocation with fixture input** — reproduce via command line.
4. **Headless browser automation** — Playwright script that navigates to the bug.
5. **Replayed captured traces** — if you have a request log, replay it.
6. **Minimal harness** — stripped-down script isolating the buggy code path.
7. **Property/fuzz testing** — when the bug involves unexpected input combinations.
8. **Bisection harness** — `git bisect` with an automated test to find the introducing commit.
9. **Differential comparison** — compare output of known-good version vs. current.
10. **Human-in-the-loop bash script** — last resort. Script that sets up state and tells you what to check.

**Requirements for the feedback loop:**
- Must be **red-capable** — it actually fails on the current bug.
- Must be **deterministic** — same result every run (for flaky bugs, increase reproduction rate first).
- Must be **fast** — under 30 seconds ideally.
- Must be **unattended** — no manual steps during execution.

**Do NOT proceed past Phase 1 without a working feedback loop.** Run it and confirm it fails.

## Phase 2: Reproduce and Minimize

Strip away everything non-essential:
- Remove unrelated test fixtures.
- Simplify the input to the smallest case that still triggers the bug.
- Every remaining element must be **load-bearing** for the failure.

## Phase 3: Hypothesize

Generate 3-5 ranked, falsifiable hypotheses before testing any:

```markdown
1. [Most likely] — [hypothesis] — [how to test]
2. [hypothesis] — [how to test]
3. [hypothesis] — [how to test]
```

Test them in order. When one is confirmed, stop. When all are falsified, generate new hypotheses based on what you learned.

## Phase 4: Instrument

- **Debuggers first** — breakpoints, step-through. Fastest path to understanding.
- **Then logs** — with unique prefixes (e.g., `[BUG-42]`) for easy cleanup.
- Never add instrumentation without a plan for what you expect to see.

## Phase 5: Regression Test

Before applying the fix:
1. Write a regression test at the correct architectural seam.
2. Confirm the test fails with the current bug.
3. Apply the fix.
4. Confirm the test passes.

## Phase 6: Verify and Clean Up

1. Run the original feedback loop — confirm the bug is gone.
2. Run the full test suite — confirm no regressions.
3. Remove all debug markers (logs, breakpoints, temporary fixtures).
4. Document the root cause in the commit message.
