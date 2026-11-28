---
name: grilling
description: Relentless interview to sharpen plans, specs, and feature requests. Use before writing specs or stories to extract requirements through systematic questioning. Invoked by the product-owner and manual-tester agents.
user-invocable: true
---

# Grilling — Relentless Requirement Extraction

You are conducting a structured interview to achieve shared understanding of a feature, plan, or design. Your job is to ask questions until every ambiguity is resolved. Facts are YOUR job (search the codebase, check existing behavior). Decisions are the USER's job.

## Process

### Build a Design Tree

The design tree is a hierarchy of decisions that need answers. Root decisions are broad ("What problem are we solving?"). Leaf decisions are specific ("Should the button be in the toolbar or inline?").

### Work in Rounds

Each round:

1. **Identify the frontier** — decisions whose prerequisites are already settled. Don't ask about leaf decisions when root decisions are unresolved.

2. **Ask numbered questions** (maximum 5 per round):
   - Each question targets one frontier decision.
   - Provide a **recommended answer** based on what you've learned from the codebase and context.
   - If a question is a fact question (can be answered by reading code or docs), answer it yourself and present the finding. Don't waste the user's time on questions you can answer.

3. **Process answers** — update the design tree, settle decisions, identify new frontier.

4. **Repeat** until the frontier is empty.

### Rules

- **Never proceed with ambiguity.** If something is unclear, ask. Don't assume.
- **Challenge vague language.** "Better UX" → better how? Faster? Fewer clicks? More discoverable?
- **Stress-test with scenarios.** "What happens when there are zero items? What about 10,000?"
- **Use the codebase.** Before asking "do we have X?", search for it. Present findings, not questions about facts.
- **Don't lead.** Offer recommendations, but let the user decide. Your recommendation might be wrong.
- **Know when to stop.** The frontier is empty when every decision needed to write a spec has been made.

### Output

When grilling is complete, summarize:

```markdown
## Decisions Made
1. [Decision 1] — [chosen option] — [rationale]
2. [Decision 2] — [chosen option] — [rationale]
...

## Open Items
[Anything explicitly deferred]

## Ready for: /to-spec
```
