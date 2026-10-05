---
name: to-spec
description: Converts a grilling conversation or feature description into a formal specification document. Does not conduct new interviews — synthesizes what's already been discussed. Use after grilling is complete.
user-invocable: true
---

# To-Spec — Conversation to Specification

Synthesize the current conversation into a structured specification. Do NOT conduct new interviews — if information is missing, note it in "Open Items" rather than asking.

## Process

1. **Explore the codebase** to understand current state. Apply existing domain vocabulary.
2. **Identify testing seams** — where automated tests should verify behavior. Prefer existing seams; create minimal new ones.
3. **Generate the specification** using the template below.
4. **Save** to `.scratch/<PT-xxx>-<feature-slug>/spec.md`, where `<PT-xxx>` is the ticket this spec is for. If no ticket exists yet, note that in "Open Items" and use `.scratch/<feature-slug>/spec.md` until one is filed — then rename the directory.

## Specification Template

```markdown
# Spec: [Feature Name]

## Problem Statement
[User-facing problem description. Who is affected, what pain they feel, how often.]

## Solution
[User-facing solution overview. What changes for the user, not how it's built.]

## User Stories

1. **As a** [persona], **I want to** [action], **so that** [outcome].
   - Given [precondition], When [action], Then [result]
   - Given [precondition], When [action], Then [result]

2. **As a** [persona], **I want to** [action], **so that** [outcome].
   - Given [precondition], When [action], Then [result]

[Continue for all stories...]

## Implementation Decisions

### Modules Affected
- [module] — [what changes]

### API Contracts
- [endpoint] — [method] — [request/response shape]

### Schema Changes
- [table] — [column added/modified/removed]

### Architecture Notes
- [Decisions about patterns, boundaries, data flow]

## Testing Decisions

### Testing Seams
- [Seam 1] — [what's tested at this boundary]
- [Seam 2] — [what's tested at this boundary]

### Edge Cases to Cover
- [Edge case 1]
- [Edge case 2]

### Performance Concerns
- [Concern 1]

## Screen Designs
[Per-screen specs: components, data, interactions, navigation]

## Out of Scope
- [Item 1] — [why excluded]
- [Item 2] — [why excluded]

## Definition of Done
- [ ] All acceptance criteria implemented and tested
- [ ] Architecture review approved
- [ ] Manual testing passed (happy, unhappy, edge, corner)
- [ ] Automation tests passing (Playwright, headless)
- [ ] No regressions in existing test suite
- [ ] Code review approved
- [ ] Changelog updated
- [ ] Help docs updated (if user-visible behavior changed)
- [ ] API docs updated (if endpoints changed)

## Open Items
- [Anything deferred or needing future decision]
```
