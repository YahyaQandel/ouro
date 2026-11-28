# Memory retrieval

Searches the agent memory store before a pipeline run begins. Surfaces
relevant past experience so the agents make better decisions.

## Trigger

Invoked by the orchestrator at Step 0 (Initialize), after reading the ticket
but before invoking the Product Owner. Also usable by any agent that wants
to check past experience for a specific question.

## Process

### 0. Check there is anything to search

If `memory/` does not exist, or its `episodes/`, `lessons/`,
`observations/` and `strategies/` folders are all empty, stop here and
return `memory: none`. Do not write a brief that says nothing.

### 1. Analyze the task

From the ticket, extract:

- **Task type**: frontend, backend, refactor, bugfix, api, infra, etc.
- **Keywords**: module names, feature areas, technologies involved
- **Affected files/modules**: if known from the ticket description

### 2. Search episodes

Read all files in `memory/episodes/`. For each, check:

- Does the `task_type` match?
- Do any keywords overlap with the `summary` or `applicable_to` fields?
- Was there a failure or rework that is relevant?

Rank by:

```
relevance = keyword_overlap x confidence x recency_factor
```

Where `recency_factor` = 1.0 for runs in the last 10, 0.8 for last 20,
0.5 for older.

Select the **top 3 most relevant episodes**. Do not dump all episodes into
context.

### 3. Search lessons

Read all files in `memory/lessons/`. For each:

- Does `applicable_to` overlap with the current task type or keywords?
- Is `confidence` above 0.5?
- Is it not contradicted (or contradicted with resolution)?

Select **all applicable lessons** with confidence > 0.5. These are concise
one-liners so including several is cheap.

### 4. Search observations

Read `memory/observations/`. Include observations with:

- Relevant `applicable_to` match
- Confidence > 0.4
- No more than 3 observations (these are unconfirmed, keep them brief)

Label them clearly as unconfirmed when presenting.

### 5. Search strategies

Read all files in `memory/strategies/`. For each:

- Does `applicable_to` match the current task?
- Is `confidence` above 0.3? (strategies with very few data points are still
  worth considering)

Rank by:

```
strategy_score = task_relevance x confidence x recency x success_rate
```

Do not blindly pick the highest success rate. A strategy with 2/2 wins
(confidence 0.4) should rank below one with 8/10 wins (confidence 0.85).

Select the **top 2 strategies** as candidates.

### 6. Produce the memory brief

Output a concise document that the orchestrator injects into the pipeline
context. Format:

```markdown
## Memory Brief for PT-NNN

### Relevant lessons (confirmed)
- Always check dark mode CSS variables when adding new React components
  (confidence: 0.85, from 3 runs)
- TQL parser edge cases: empty string and unicode need explicit tests
  (confidence: 0.90, from 4 runs)

### Observations (unconfirmed, use with caution)
- CSRF token refresh may fail on long-idle sessions (confidence: 0.5, 1 run)

### Relevant past runs
- **TICKET-115** (frontend, scaffold React app): Score 0.92. Lesson: shadcn
  components need explicit Tailwind dark: variants.
- **TICKET-112** (backend, session auth): Score 0.78. 2 bug-fix iterations
  because CSRF form field extraction was tested only for JSON, not
  multipart.

### Suggested strategies
1. **check-existing-patterns-first** (8/10 success, confidence 0.85):
   Before implementing, search the codebase for an existing pattern that
   does something similar and follow it.
2. **test-csrf-early** (3/4 success, confidence 0.6): For any auth-related
   task, write CSRF test cases before implementation.

### Warnings
- TICKET-113 failed because /api/v1/me returned different fields than
  expected. If this task touches /me endpoint, read the actual response
  first.
```

### 7. Hand off

The orchestrator passes this brief to:

- **Product Owner** — so the spec accounts for known pitfalls
- **Developer** — so implementation avoids past mistakes
- The brief is also saved to `.scratch/<feature-slug>/memory-brief.md`

## Rules

- **Concise over comprehensive.** The brief should be under 40 lines. Agents
  have limited context — flooding them with history defeats the purpose.
- **Confidence matters.** Never present a 0.3-confidence observation as if
  it were established fact. Label everything with its confidence level.
- **Recency matters.** A lesson from 50 runs ago with no recent confirmation
  is less trustworthy than one from 5 runs ago.
- **No retrieval is fine.** If there are no relevant memories (first run, or
  a completely new task type), say so and move on. Do not fabricate relevance.
