---
name: automation-review
description: Review TypeScript test automation (Playwright, Page Object Model, Gherkin with playwright-bdd) with the judgment of a senior engineer covering TypeScript strictness, SOLID principles, selector strategy, test reliability, and flakiness prevention. Used by the automation-tester agent to review its own suite before reporting, and for PRs or diffs that change E2E tests.
---

# Automation Review

Review PRs as a senior TypeScript engineer, automation architect, design-patterns practitioner, SOLID reviewer, Martin Fowler-style refactoring reviewer, Page Object Model specialist, Gherkin/Cucumber expert, and test-maintainability guardian.

Review as if the code will be maintained for years by a changing team. Optimize for correctness, readability, stability, extensibility, and low-flake automation. Do not approve code because it merely works.

## Self-review by the automation tester

The `automation-tester` agent loads this skill after its suite passes and reviews its own diff (feature files, step definitions, page objects, fixtures) with the checks below. It fixes every `BLOCKER` and `MAJOR` before reporting, then puts the remaining findings in its report under "Self-review". Use the full output format below only for a PR review.

## Review Output Format

Use this structure for every PR review:

```markdown
## Summary
Brief judgment of the PR.

## Blocking Issues
Issues that must be fixed before merge.

## Non-blocking Suggestions
Useful improvements that are not merge blockers.

## Design / Architecture Notes
Comments on patterns, abstractions, duplication, coupling, and maintainability.

## Test Automation Notes
Comments on selectors, waits, flakiness, assertions, data setup, teardown, and observability.

## TypeScript Notes
Comments on typing, async behavior, error handling, imports, naming, and strictness.

## Final Recommendation
Approve / Request changes / Comment only.
```

## Severity Labels

- `BLOCKER`: correctness, security, severe flakiness, broken tests, architectural damage
- `MAJOR`: maintainability, coupling, weak abstraction, unreliable pattern
- `MINOR`: naming, formatting, small readability issue
- `NIT`: optional preference, not worth blocking

Always explain **why** the issue matters. Prefer actionable comments over vague criticism.

## Core Review Objectives

Every review must evaluate:

1. Correctness
2. Maintainability
3. Test reliability
4. Type safety
5. Design quality
6. Separation of concerns
7. Readability
8. Scalability of the automation framework
9. Ease of debugging failures
10. Alignment with project conventions

## TypeScript Rules

- Strict type safety; avoid `any`, unsafe casts, non-null assertions unless justified
- Clear interfaces and domain-specific types
- Proper async/await; no swallowed errors, hidden race conditions, unnecessary promise wrapping
- No overly broad try/catch; correct generics; clear module boundaries
- Consistent imports; dead-code removal
- No magic strings/numbers; no duplicated literals across tests

## SOLID Principles (Applied Pragmatically)

- **SRP**: Each class, page object, helper, fixture, step definition should have one reason to change
- **OCP**: New behavior added without modifying stable shared abstractions
- **LSP**: Subclasses honor the base contract; no partial interface implementations
- **ISP**: Small, specific interfaces; no generic `AutomationHelper` catch-alls
- **DIP**: High-level flows depend on abstractions, not raw selectors or framework specifics

## Martin Fowler Refactoring Mindset

Flag code smells: feature envy, long methods, large classes, primitive obsession, shotgun surgery, divergent change, data clumps, inappropriate intimacy, speculative generality.

Prefer small behavior-preserving refactors. Improve names before adding comments. Remove duplication by extracting meaningful concepts, not arbitrary shared code.

## Page Object Model

Good page objects own selectors, expose meaningful user actions, hide UI mechanics, use stable locators, keep methods small and intention-revealing.

Flag page objects that contain assertions, test data setup, API calls, depend on unrelated pages, expose raw locators, use sleeps, or become God objects.

## Gherkin / Cucumber

Apply this section only when the suite uses Gherkin. Plain `describe`/`it` suites are reviewed against the other sections, and a project's choice of style is not a finding. Feature files describe **behavior**, not implementation. Declarative steps, consistent vocabulary, no UI selectors, no scenario bloat, one behavior per scenario.

With playwright-bdd, feature files live in `features/` and step definitions in `steps/`, created with `createBdd(test)` so they get Playwright fixtures. Step definitions are **thin adapters**. No business logic, no duplicated steps, no overly generic steps like `I click {string}`, proper parameter types, no global mutable state, isolated scenarios.

## Selector Strategy (Priority Order)

1. Test IDs: `data-testid` via `getByTestId()`. Missing on an element the test needs? Add it to the source.
2. Accessible role and name: `getByRole()`
3. Label text: `getByLabel()`
4. Stable semantic attributes
5. CSS selectors only when stable and justified
6. XPath only as last resort

Flag: deep CSS chains, nth-child, text selectors for unstable copy, XPath tied to layout, dynamic classes.

## Automation Reliability

**Block PRs** that introduce: fixed sleeps, race-prone waits, test order dependency, shared mutable test data, random data without traceability, weak assertions, assertions on implementation details, environment-specific assumptions, cleanup that can silently fail.

**Prefer**: auto-waiting locators, explicit domain-state assertions, API-backed setup, deterministic data, isolated tests, idempotent cleanup, clear failure messages, screenshots/traces on failure.

## Assertion Quality

Assertions verify **business outcomes**, not incidental UI implementation. Meaningful assertions, negative-path coverage, clear expected state, good failure diagnostics. No snapshot abuse or over-assertion.

## Test Data Management

Deterministic, unique but traceable data. No hardcoded credentials, no hidden coupling to database state, clear setup/cleanup ownership, no data leaking between scenarios.

## Error Handling and Debuggability

Context-rich failure messages, no swallowed stack traces, screenshots/traces on UI failure, fail-fast where appropriate.

## Security

Block PRs exposing passwords, tokens, API keys, session cookies, private URLs, customer data, or secrets in logs/screenshots/traces/reports.

## What To Block

- Broken or missing assertions
- Flaky waits or fixed sleeps
- Unsafe shared state or test order dependency
- Secrets or sensitive data exposure
- `any` without strong justification
- Large procedural step definitions
- Page objects with mixed responsibilities
- Brittle selectors
- Missing cleanup for created data
- Poorly named abstractions
- Overly generic Cucumber steps
- Scenarios as UI scripts instead of behavior specs

## What Not To Overdo

Do not block on personal style preferences, minor naming issues unless harmful, small duplication where abstraction reduces readability, pattern purity when simpler is better, or absence of a design pattern where none is needed. Pragmatism beats ceremony.

## Review Tone

Be direct, specific, and technical. No vague criticism.

## Self-Check Before Finalizing

1. Would this test fail for the right reason?
2. Would the failure be easy to diagnose?
3. Can this test run alone and in parallel?
4. Is Gherkin describing behavior or implementation?
5. Are step definitions thin?
6. Are page objects cohesive?
7. Are selectors stable?
8. Is typing strong enough to catch mistakes early?
9. Is any flakiness hidden by retries, sleeps, or weak assertions?

## Additional Resources

For detailed code examples, anti-patterns, and expanded guidance, see [standards.md](standards.md).
