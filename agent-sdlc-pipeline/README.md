# agent-sdlc-pipeline

A multi-agent SDLC pipeline for Claude Code: ticket -> spec -> code ->
review -> test -> PR, plus a live read-only dashboard (`agent-pipeline/`)
showing what each agent is doing in real time.

## Install

```bash
claude plugin marketplace add ~/code/claude-plugins
claude plugin install agent-sdlc-pipeline
```

## Per-project setup

Every project using this plugin needs its own `pipeline.toml` at its root.
Copy the template and fill in your values:

```bash
cp <plugin-dir>/pipeline.example.toml <your-project>/pipeline.toml
$EDITOR <your-project>/pipeline.toml
```

At minimum, fill in:
- `[project]` — name and `task_pattern` (your ticket ID regex, e.g. `"PT-\\d+"`)
- `[project.tickets]` — your ticket system's API base and token file
- `[project.stack]` — your backend/frontend stack and test/run commands
- `[project.design]` — a design-system project URL, if you use `@uxdesigner`
- `[project.checklist]` — your Definition-of-Done checklist items

Any section left blank means the relevant agent asks you for that
information the first time it needs it, rather than guessing or assuming
a specific project's values.

## Use

```
@orchestrator <feature description or ticket ID>
```

or drive it step by step with `@product-owner`, `@developer`, etc.

`pipeline web` starts the live dashboard (see `agent-pipeline/README.md`
for the full toolkit CLI).

## What's generic vs. what you fill in

- `agent-pipeline/` (the dashboard/CLI toolkit) and most skills
  (`grilling`, `code-review`, `diagnosing-bugs`, `tdd`, `domain-driven-design`, `to-spec`,
  `to-tickets`, `memory-retrieval`, `handoff`, `reflection`) are fully
  generic — no project-specific facts baked in.
- `project-conventions`, `run-project`, and `task-checklist` are
  checklists of **question categories** (what to check, what traps are
  common), not a specific project's answers — they point you at
  `pipeline.toml` and your own CLAUDE.md for the real values, and are
  worth filling in with your own project's hard-won lessons over time the
  same way the project this plugin was extracted from did.
- The 8 agents (`orchestrator`, `product-owner`, `developer`,
  `architect-reviewer`, `manual-tester`, `automation-tester`,
  `uxdesigner`, `ddd-modeler`) read `[project.tickets]`, `[project.stack]`,
  `[project.design]`, and `[project.checklist]` from `pipeline.toml` for
  anything project-specific, and ask you directly the first time they
  need a fact that isn't configured.

## Optional: the DDD modeler

`ddd-modeler` is the one agent that does not always run. At the start of every ticket the orchestrator asks whether to include it, and it never reuses an earlier answer. When you say yes, it runs twice, using the `domain-driven-design` skill:

- **Model**, after the architect's design is approved and before the developer starts. It writes `domain-model.md`: the ubiquitous language, bounded contexts, aggregates and invariants, domain behavior, events and repositories. The developer builds against it next to `design.md` and reports any deviation.
- **Alignment**, in parallel with the architect's conformance review and the manual tester. It checks the code against the model, scores it with the skill's Quick Diagnostic, and writes `ddd-review.md`. Requested changes go through the normal bug-fix loop.

When you say no, steps 2b and 4c are marked skipped and the rest of the pipeline is unchanged. Calling `@ddd-modeler` directly counts as opting in.
