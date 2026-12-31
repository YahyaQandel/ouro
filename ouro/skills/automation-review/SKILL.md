---
name: automation-review
description: Short standard for writing and reviewing Playwright E2E test automation in TypeScript, Gherkin or describe/it. Covers core principles, anti-patterns, selector strategy and the design patterns to use when they simplify the suite (singleton, factory, strategy, OOP, SOLID, Page Object Model). Used by Ouro's automation-tester to review its own suite, and for any PR that changes E2E tests.
---

# Automation Review

Write and review E2E tests against the sections below. Tag each finding `BLOCKER` (wrong result, flaky, leaks secrets), `MAJOR` (hard to maintain, brittle), `MINOR` or `NIT`, and say why it matters.

## Core Principles

- **Follow the project's style.** Gherkin (`.feature` + steps) or describe/it, whichever the project already uses. Never convert a suite. Follow its conventions too: selector helper or decorator, file suffixes (`.page.ts`, `.popup.ts`), base URL in config with paths in page objects.
- **Page Object Model always.** Selectors and page interactions live only in page objects.
- **No assertions in page objects.** Page objects expose actions and state; tests (or `Then` steps) assert.
- **Behavior, not implementation.** Assert what the user sees and the business outcome, not internals.
- **Real end to end.** Mock only third-party services, never your own backend; frontend-only cases belong in frontend unit tests. A scenario must exercise the behavior it names, through a full flow, not re-read data it just entered. Cover negative and edge paths (ESC, click outside) and each rule's variants: case- and whitespace-insensitive matches, multi-value inputs, access across tenants or organizations. Security checks cover the whole path (stored encrypted but returned decrypted is half a check). Behavior the UI can't reach goes in an API-level test.
- **Deterministic.** No fixed sleeps. Wait on elements, responses or web-first assertions. Timeouts live in config. Fix a wait problem now; TODOs get skipped.
- **Match the real product.** Check the source or UI before writing expected copy: exact wording, case, punctuation, apostrophes. Text split across elements gets one assertion per element. Model the states in between (unsaved-changes dialog, submit disabled until dirty, form opening in a default mode). Assert what ships; if it differs from the intended design, raise it with product instead of asserting behavior that doesn't exist. Prefer an empty-state test ID over its copy. Keep `@manual` scenarios just as accurate.
- **Independent.** Each test creates its own data through the API (not the UI), runs alone or in parallel, and cleans up.
- **Exact assertions.** `await expect(locator)` web-first assertions with exact matching (`toBe`, `toHaveText`); `toContain` only with a stated reason. An assertion must not pass by accident: assert the empty state for an empty list, compare counts before and after for "nothing changed". `toBe(true)`, never `toBeTruthy()` (`[]`, `{}`, `-1` pass it). Let `expect` fail; `throw` only as a type guard.
- **Gherkin structure.**
  - `Given` is state, `When` is action, `Then` only asserts. Nothing after a `Then` but assertions; no navigation in `Then`. `When … And …`, never two `When`s.
  - Background holds only declarative `Given` preconditions, including setup repeated in every scenario. Pick Rule or Background and stay with it.
  - One behavior per scenario, titled for what it tests. Scenario Outline when only data changes, with a description column if row intent isn't obvious.
  - Features carry the data: full expected messages, expected end values, descriptive test file names, one explicit step per field. Table columns mean what they say and hold typed values (`yes`/`no`). Numbers unquoted with `{int}`/`{float}`.
  - Stay on the one thing tested: no unrelated options or details that suggest false links (listing Report beside Query).
  - Assert order only when order is the point. One parameterized feature instead of copies across modules.
- **Thin, honest steps.** Step text matches exactly what the step does and the real control (multi-select, not single; a placeholder is not a value). Steps only call page objects and get test data from the feature. Quote only real parameters. One shared vocabulary (lowercase, consistent a/the, one word for popup/sheet, one verb for typing). Cross-cutting steps in a common file, the rest in their domain file.

## Design Patterns

Use a pattern only when it removes duplication or a real branch. A plain function beats a pattern that adds nothing.

- **Page Object Model**: one class per page or component, exposing intention-revealing actions (`submitOrder()`, not `clickButton('Submit')`). Names follow the UI and the user's intent, without repeating the class context (`DeleteCasePopup.clickConfirm()`). Locators are named fields; internal sync helpers stay private.
- **OOP**
  - *Encapsulation*: locators are private; callers use actions and state getters.
  - *Inheritance*: one shallow `BasePage` (and `BasePopup` / `BaseSheet`) for shared mechanics; generic methods like `clickButton` live there, not in children. No deep hierarchies.
  - *Abstraction*: tests speak domain (`loginAs(customer)`), not Playwright calls. Forms that share fields share an interface.
  - *Composition*: shared widgets are components (`ToastComponent`, `CaseCard`), used as `casesList.case.getByName(x).delete()`.
- **Factory**: builds test data and page objects (`UserFactory.customer()`, unique traceable values) so tests don't hand-roll objects.
- **Strategy**: swaps one interchangeable behavior behind an interface, e.g. login by UI vs API session, or data setup by API vs seed. No `switch` over environments or roles in tests.
- **Singleton**: only for read-only, process-wide things such as resolved config or a typed API client (one per scenario, not one per step). Never for mutable test state; per-test state goes in fixtures.
- **SOLID** (without Liskov)
  - *Single responsibility*: a page object, fixture, helper or step has one reason to change. File I/O, text utilities and teardown stay out of page objects.
  - *Open/closed*: add a page object, strategy or factory method instead of editing a shared helper for each new case.
  - *Interface segregation*: small, specific interfaces; no catch-all `AutomationHelper`.
  - *Dependency inversion*: tests depend on page objects, fixtures and strategies, not raw selectors or framework details.
- **One source of truth**: field lists and constants defined once, named for the current product (`as const` array, type derived from it); return real types (numbers as `number`, typed table rows).

## Selector Strategy

1. `data-testid` via `getByTestId()`: always first. Missing? Add it to the source.
2. A stable `id` (`#submit-order`): when there's no test ID. Never auto-generated ids (`:r1:`, `ember123`, hashes).
3. `getByRole()`: interactive elements without a test ID or stable id.
4. `getByLabel()`: labelled form fields without a test ID or stable id.
5. `getByText()`: static content only, never interactive elements.

With no source access, use the highest option the app already has instead of adding a test ID.

Forbidden: CSS class selectors, XPath, `nth-child` or deep CSS chains, UI-kit internals (`[data-slot]`), pixel coordinates (click a known backdrop instead), fallback chains of locators, CSS color checks (assert a semantic attribute), and any selector outside a page object.

## Anti-Patterns

- `page.waitForTimeout()`, fixed sleeps, hand-written retry loops (use `expect.poll` / `toPass`), per-method timeouts.
- Tests that depend on another test's data or order.
- Assertions, API calls, test data setup or teardown inside page objects.
- `expect(await isX()).toBe(...)` instead of a retrying locator assertion; `getMessage()` called just to wait.
- Hardcoded records, credentials, magic numbers or strings; data that can't be traced to its test.
- Changing the input under test (e.g. trimming before a trim test).
- Screenshot or pixel assertions where a DOM or API check works.
- Asserting on the UI before the API call it depends on has finished.
- Gherkin written as UI scripts (`When I click the submit button`) or generic steps (`I click {string}`).
- A `{string}` parameter that only accepts one value; duplicate, empty or unused steps; unused parameters.
- Logic (loops, branching, data building) in step definitions, test bodies or `Before` hooks.
- God page objects, one-line wrappers, duplicate aliases, `@deprecated` copies, stub methods that do nothing.
- `any`, non-null `!` without a guard, swallowed errors (`catch {}`, `.catch(() => false)`), lookups that return `''` for an unknown key instead of throwing.
- Commented-out code, unused files or methods, dead branches, `async` without `await`, unrelated reformatting.
- Retries used to hide flakiness.
- Secrets or customer data in logs, traces, screenshots or reports.

## Integration with Other Agents

Use this section only inside Ouro; elsewhere, apply the rest of the skill to the diff you're reviewing.

- **automation-tester** loads this skill after its tests pass and reviews its own diff. It fixes every `BLOCKER` and `MAJOR`, then lists the remaining `MINOR` and `NIT` under "Self-review" in `automation-report.md`.
- **orchestrator** blocks Step 5 while any `BLOCKER` or `MAJOR` is open.
- **developer** receives requests for missing `data-testid` attributes, when the source is editable.
- **Security bugs** found while testing go to their own ticket, outside the PR.
- **PR descriptions**: correct any claim that turns out wrong (a local environment artefact is not a failing `main`).
