---
name: handoff
description: Compacts the current conversation into a handoff document for another agent session. References artifacts by path instead of restating them. Used by the orchestrator for agent-to-agent transitions.
user-invocable: true
arguments: [focus]
---

# Handoff — Agent-to-Agent Context Transfer

Create a concise handoff document that enables a fresh agent session to continue work without redundant information.

## Process

1. **Summarize** the current conversation's key decisions, findings, and state.
2. **Reference artifacts by path** — don't restate content that exists in files:
   - Specs: `.scratch/<feature>/spec.md`
   - Tickets: `.scratch/<feature>/tickets/`
   - Reports: `.scratch/<feature>/*.md`
   - Code: `path/to/module.py:line`
   - Tests: `tests/test_module.py`
3. **Redact sensitive data** — API keys, passwords, tokens, PII.
4. **Include suggested skills** — which skills the next agent should invoke.
5. **Orient toward $focus** — what the next session will be working on.

## Output

Save to OS temp directory (not the workspace):

```markdown
# Handoff: [Feature/Task Name]

## Context
[1-3 sentences about what this work is and where it stands]

## Artifacts
- Spec: `.scratch/<feature>/spec.md`
- Tickets: `.scratch/<feature>/tickets/`
- [Other relevant files by path]

## Decisions Made
- [Decision 1] — [rationale]
- [Decision 2] — [rationale]

## Current State
[What's done, what's in progress, what's blocked]

## Next Steps
[What the receiving agent should do first]

## Suggested Skills
- [skill-name] — [why]

## Caveats
[Anything the receiving agent should watch out for]
```
