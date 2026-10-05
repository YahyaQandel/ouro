---
name: to-tickets
description: Breaks a spec into tracer-bullet tickets — vertical slices with blocking dependencies. Each ticket cuts a complete path through all layers (schema, API, UI, tests). Use after a spec is approved.
user-invocable: true
---

# To-Tickets — Spec to Vertical Slice Tickets

Break the approved specification into implementable tickets. Each ticket is a **tracer bullet** — a narrow but complete path through every layer of the stack.

## Rules

### Vertical Slicing
- Each ticket cuts through **all layers**: database schema, backend logic, API endpoint, frontend component, tests.
- A completed ticket is independently demoable and verifiable.
- Each ticket fits in a single context window — small enough for one agent session.
- NO horizontal slices ("build all the models", "build all the endpoints", "build all the UI"). Each slice delivers observable behavior.

### Dependency Ordering
- Identify **blocking edges** — which tickets must complete before others can start.
- Number tickets by dependency order.
- The **frontier** is the set of tickets with no unfinished blockers — these can start immediately.

### Wide Refactors
For changes that touch many files (renames, pattern migrations):
- Use **expand-contract**: add the new form alongside the old, migrate call sites in batches, delete the old form.
- Each batch is its own ticket.

## Ticket Format

Save tickets to `.scratch/<feature-slug>/tickets/`:

```markdown
# Ticket [NN]: [Title]

## What to Build
[Concise description of the complete vertical slice]

## Blocked By
- Ticket [XX]: [title]
- Ticket [YY]: [title]
(or "None — this is on the frontier")

## Layers Touched
- [ ] Schema: [table/column changes]
- [ ] Backend: [module, function]
- [ ] API: [endpoint, method]
- [ ] Frontend: [component, page]
- [ ] Tests: [test file, seam]

## Acceptance Criteria
- [ ] Given [precondition], When [action], Then [result]
- [ ] Given [precondition], When [action], Then [result]

## Notes
[Implementation hints, references to spec sections, caveats]
```

## Process

1. Read the spec from `.scratch/<feature-slug>/spec.md`.
2. Explore the codebase to understand which layers each story touches.
3. Decompose stories into vertical slices. One story may become 1-3 tickets.
4. Identify blocking edges between tickets.
5. Number tickets by dependency order (frontier tickets first).
6. Present the ticket graph to the user for approval:
   - Show the frontier (what can start now).
   - Show the dependency chain (what unlocks what).
   - Ask: "Are these slices the right granularity?"
7. Save approved tickets to `.scratch/<feature-slug>/tickets/`.

## Output

```markdown
## Ticket Graph: [Feature Name]

### Frontier (can start now)
- Ticket 01: [title]
- Ticket 02: [title]

### Dependency Chain
Ticket 01 → Ticket 03 → Ticket 05
Ticket 02 → Ticket 04 → Ticket 05

### All Tickets
[List with blocking edges]
```
