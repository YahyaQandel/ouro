# Reflection

Post-pipeline analysis that extracts reusable knowledge from a completed run.
Invoked by the orchestrator after the PR is created (or after a pipeline halt).

## Trigger

When the orchestrator completes a pipeline run — whether it succeeded, failed,
or was halted — invoke this skill to record what happened and what to learn
from it.

## Inputs

You need access to these `.scratch/<feature-slug>/` artifacts:

- `pipeline-status.md` — which steps passed/failed and how many iterations
- `spec.md` — what was supposed to be built
- `dev-report.md` — what was actually built
- `arch-review.md` — architectural findings
- `test-report.md` — manual test results and bugs
- `automation-report.md` — E2E test results
- `agent-logs/` — full agent interaction logs

Also read the ticket from this project's configured ticket system
(`[project.tickets]` in `pipeline.toml`) to get the task description.

## Depth

Reflection is bookkeeping: it costs model output and never becomes code, so
size it to what the run can teach.

- **Short form** — the run reached the PR with no bug-fix round, no halt, and
  every verdict on the first pass. Read only `pipeline-status.md` and the
  verdict lines of the reports (Grep them; do not read the reports or
  `agent-logs/`). Write the episode (step 3) with the evaluation block and a
  one-line summary, update the metrics (step 7), and stop. Skip the
  observation, lesson and strategy steps: one clean run confirms nothing new.
- **Full form** — everything else: a halt, any bug-fix round, a changed
  verdict, or a surprise worth explaining. Run all the steps below and read
  the artifacts and logs they need.

The orchestrator does not invoke this skill for a clean Light run at all.

## Process

### 1. Evaluate the run

Answer these questions honestly, using evidence from the artifacts:

- **Did it succeed?** Was the PR created with all agent approvals?
- **Correctness**: Did the implementation match the spec? Were there bugs?
- **Efficiency**: How many bug-fix iterations? Were there unnecessary steps?
- **Cost**: How many agent invocations total?
- **What broke?** Which agent found issues, and what kind?

Produce a structured evaluation:

```yaml
success: true/false
score: 0-1         # overall quality
correctness: 0-1   # did it match the spec
efficiency: 0-1    # minimal waste (1 = no rework, 0 = max iterations)
bug_count: N
bug_fix_iterations: N
architect_verdict: "APPROVED" / "APPROVED WITH NOTES" / "CHANGES REQUESTED"
test_pass_rate: 0-1
errors: []          # list of things that went wrong
```

### 2. Reflect

Answer these questions:

1. What was the task type? (frontend, backend, refactor, bug fix, API, etc.)
2. What strategy was used? (if one was selected from `memory/strategies/`)
3. What worked well?
4. What failed or caused rework?
5. Why did it fail? (root cause, not symptom)
6. Which actions were unnecessary?
7. What should be done differently next time?
8. Is this lesson specific to this ticket, or reusable across tasks?
9. What confidence should the lesson have? (0-1)

### 3. Write the episode

Create a YAML file at `memory/episodes/<run-id>.yaml`:

```yaml
run_id: "<feature-slug>-<date>"
ticket: "PT-NNN"
task_type: "frontend"  # or backend, refactor, bugfix, api, etc.
summary: "One line describing what was built"
strategy_used: "strategy-name or null"

evaluation:
  success: true
  score: 0.88
  correctness: 0.95
  efficiency: 0.75
  bug_count: 2
  bug_fix_iterations: 1
  architect_verdict: "APPROVED WITH NOTES"
  test_pass_rate: 0.97
  errors: []

reflection:
  what_worked:
    - "TDD caught the edge case before manual testing"
    - "PO spec was detailed enough that no clarification was needed"
  what_failed:
    - "Dark mode CSS was missed on the new component"
  root_cause: "Developer agent did not check dark mode variables for new UI elements"
  unnecessary_actions: []
  next_time: "Add dark mode check to developer's self-review step"

candidate_observations:
  - observation: "New React components need explicit dark mode CSS variable check"
    confidence: 0.6
    applicable_to:
      - "frontend"
      - "react"
      - "ui"
    evidence:
      - "<this run_id>"

strategy_update:
  strategy: "strategy-name"
  outcome: "success"
  score: 0.88

usage:                       # from `pipeline --task <KEY> usage --json` -> totals
  plugin_version: "0.4.0"    # .claude-plugin/plugin.json of the plugin that ran
  agents: 6
  turns: 140
  total_tokens: 11800000
  cost_units: 2300000
  avg_context: 82000
  most_expensive: {role: "developer", turns: 34, cost_units: 610000}
  developer_parts: 2         # developer agents in Step 3, continuations included
  lines_changed: 1436        # insertions from `git diff --shortstat <base>...HEAD`
  cost_units_per_line: 1600

timestamp: "2026-08-31T12:00:00Z"
```

### 4. Write or update observations

For each candidate observation from the reflection:

**If the observation is new**: Create a file in `memory/observations/`:

```yaml
observation: "New React components need explicit dark mode CSS variable check"
confidence: 0.6
applicable_to:
  - "frontend"
  - "react"
evidence:
  - "run-id-1"
created: "2026-08-31T12:00:00Z"
last_confirmed: "2026-08-31T12:00:00Z"
contradiction_count: 0
```

**If a similar observation already exists**: Add the new run ID to its
`evidence` list and increase confidence:

- 2 supporting episodes: confidence = 0.7
- 3+ supporting episodes: promote to `memory/lessons/` (see below)

**If the observation contradicts an existing lesson**: Do NOT delete the
lesson. Instead, add a `contradicted_by` field to the lesson with this run
ID, and drop its confidence by 0.15. Create the contradicting observation
separately.

### 5. Promote observations to lessons

When an observation in `memory/observations/` reaches 3+ supporting episodes
with no contradictions:

1. Move the file to `memory/lessons/`.
2. Set confidence to 0.85 or higher.
3. Add a `promoted_from` field referencing the original observation file.

Lesson format:

```yaml
lesson: "Always check dark mode CSS variables when adding new React components"
confidence: 0.85
applicable_to:
  - "frontend"
  - "react"
evidence:
  - "run-id-1"
  - "run-id-2"
  - "run-id-3"
promoted_from: "observations/dark-mode-check.yaml"
created: "2026-08-31T12:00:00Z"
last_confirmed: "2026-09-05T12:00:00Z"
contradicted_by: []
```

### 6. Update strategy statistics

If a strategy from `memory/strategies/` was used, update its file:

- Increment `success_count` or `failure_count`
- Recalculate `success_rate`
- Update `avg_score` and `avg_duration_minutes`
- Update `confidence` (higher with more data points)
- Update `last_used` timestamp
- Append the episode to `episodes` list

The `usage` block is how a change to this plugin is judged: compare
`cost_units_per_line` and `avg_context` across episodes, and name the plugin
version so a before/after split is possible. Take the figures from the
command, never estimate them. If `pipeline` is not on `PATH`, run it from the
plugin's `agent-pipeline/bin/pipeline`; if it cannot run, write
`usage: null` with the reason as a comment.

### 7. Update metrics

Update `memory/metrics.yaml`:

- Increment `total_runs` and `successful_runs` or `failed_runs`
- Recalculate rolling averages from the last 10 episodes, including
  `cost_units_per_line` from the episodes' `usage` blocks
- If 10+ runs exist, compute a new history window entry

## Rules

- **Evidence over opinion.** Every observation must cite at least one run ID.
- **No self-reinforcing loops.** One run = one observation at most. Confidence
  only rises when independent runs confirm the same pattern.
- **Preserve contradictions.** Never delete a lesson because one run disagreed.
  Record the conflict and let confidence reflect uncertainty.
- **Keep it concise.** Observations and lessons are one sentence. If you need
  a paragraph, it is too broad — split it.
- **Confidence decay.** If a lesson has not been confirmed in the last 20 runs,
  drop its confidence by 0.1 per 10-run window. Stale knowledge should not
  dominate fresh evidence.
