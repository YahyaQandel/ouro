<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="ouro/assets/logo/lockup-horizontal.svg">
    <img alt="Ouro" src="ouro/assets/logo/lockup-horizontal-on-light.svg" width="480">
  </picture>
</p>

# Ouro

[![tests](https://github.com/YahyaQandel/ouro/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/YahyaQandel/ouro/actions/workflows/tests.yml)

**Ship tickets, not prompts.** Ouro is a multi-agent delivery pipeline for Claude Code (installed as the `ouro` plugin). Hand it a ticket ID and get back a reviewed, tested pull request. Specialist agents run the whole delivery lifecycle: spec, architecture, code, review, test, PR. Every stage has a gate, so quality does not depend on remembering to ask.

- **Ticket to PR, hands-off.** One command drives the full flow, with a bug-fix loop between testers and developer.
- **Quality gates built in.** Architecture design before code, conformance review after, manual and Playwright tests, an independent PR review.
- **Fits your stack.** One `pipeline.toml` per project: ticket system, stack, design system, Definition of Done. No project facts baked in.
- **See it live.** A read-only dashboard shows which agent is doing what, in real time.

## Watch: Ouro explained (18 min)

<a href="docs/video/ouro-explained.mp4"><img src="docs/video/poster.jpg" alt="Ouro explained, 18-minute walkthrough video" width="640"></a>

A narrated walkthrough from the big picture down to every step, agent and skill. Each slide names the files to open in this repo. [Watch the video](docs/video/ouro-explained.mp4) · [chapters, file map and full narration](docs/video/guide.md)

## How it works

```mermaid
flowchart LR
    T([Ticket]) --> PO[Product Owner<br/>spec + UX]
    PO --> AR[Architect<br/>design gate]
    AR -.optional.-> DDD[DDD Modeler<br/>domain model]
    AR --> DEV[Developer<br/>TDD]
    DDD -.-> DEV
    DEV --> REV{{Parallel review}}
    REV --> ARC[Architect<br/>conformance]
    REV --> MT[Manual Tester]
    REV -.-> DA[DDD alignment]
    ARC --> FIX{Bugs?}
    MT --> FIX
    DA -.-> FIX
    FIX -- yes --> DEV
    FIX -- no --> AT[Automation Tester<br/>Playwright]
    AT --> PR([Pull Request<br/>+ independent review])
```

```mermaid
sequenceDiagram
    actor U as You
    participant O as Orchestrator
    participant PO as Product Owner
    participant A as Architect
    participant D as Developer
    participant T as Testers
    U->>O: @orchestrator PT-123
    O->>PO: draft brief, spec
    PO-->>O: approved spec
    O->>A: design
    A-->>O: design.md
    O->>D: implement (TDD)
    D-->>O: code + tests
    par review
        O->>A: conformance check
    and
        O->>T: manual tests
    end
    T-->>O: bugs
    O->>D: fix
    O->>T: Playwright regression suite
    T-->>O: all green
    O->>U: pull request, reviewed
```

## What's inside

Claude Code loads only `ouro/` as the plugin. The rest of the repo is the
marketplace entry and Ouro's own dogfooding files.

![Ouro architecture: a ticket flows from you through the orchestrator to every agent, the project files and the dashboard](docs/assets/ouro-live.gif)

```mermaid
flowchart LR
    subgraph PLUGIN["ouro/ (the plugin)"]
        direction TB
        subgraph AG["agents/"]
            ORC[orchestrator]
            PO[product-owner]
            UX[uxdesigner]
            ARC[architect-reviewer]
            DDD[ddd-modeler]
            DEV[developer]
            MT[manual-tester]
            AT[automation-tester]
        end
        subgraph SK["skills/"]
            S_ORC[memory-retrieval · reflection<br/>task-checklist · code-review · handoff]
            S_PO[grilling]
            S_DEV[project-conventions · run-project]
            S_DDD[domain-driven-design]
            S_FREE[tdd · diagnosing-bugs<br/>to-spec · to-tickets]
        end
        TK[agent-pipeline/<br/>ouro CLI + live dashboard]
        EX[pipeline.example.toml]
    end

    subgraph PROJ["your project"]
        CFG[pipeline.toml]
        MEM[memory/<br/>episodes · observations<br/>lessons · strategies · metrics]
        RUN[.scratch/&lt;run&gt;/<br/>spec · design · dev-report<br/>reviews · test-report]
    end

    ORC --> PO & ARC & DDD & DEV & MT & AT
    PO --> UX
    ORC -.uses.-> S_ORC
    PO -.uses.-> S_PO
    DEV & ARC & MT -.uses.-> S_DEV
    DDD -.uses.-> S_DDD
    EX -.copy to.-> CFG
    CFG --> ORC
    S_ORC <--> MEM
    AG --> RUN
    TK --> RUN
```

- **agents/**: the orchestrator dispatches every other agent; only the
  product owner dispatches the UX designer.
- **skills/**: loaded by the agents shown. `tdd`, `diagnosing-bugs`,
  `to-spec` and `to-tickets` are standalone; invoke them yourself.
- **agent-pipeline/**: Python stdlib CLI (`ouro`, `pipeline`) and the
  read-only dashboard that tracks each run.
- **memory/** (per project): `reflection` writes an episode after each run;
  an observation seen in 3+ episodes becomes a lesson. `memory-retrieval`
  reads it all at the start of the next run.
- **Repo root**: `.claude-plugin/marketplace.json` (registers the plugin),
  `pipeline.toml` and `memory/` (Ouro running on itself), `docs/` (original
  design and plan).

## Install

```bash
claude plugin marketplace add <path-to-this-repo>
claude plugin install ouro
```

The plugin does not put the `ouro` command on your `PATH`. The orchestrator
resolves it itself (from `PATH`, else from the plugin's
`agent-pipeline/bin/ouro`) and stops with a message if it cannot. To use
`ouro` yourself in a terminal, link it once:

```bash
ln -s <plugin-dir>/agent-pipeline/bin/ouro ~/bin/ouro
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

The live dashboard starts on its own when a ticket run starts: the
orchestrator runs `ouro web --background` and prints a URL such as
`http://127.0.0.1:7391/?task=GH-123`, which opens with that ticket selected.
A dashboard already running for the project is reused. Each ticket runs in
its own worktree, so if the port is held by another ticket's dashboard or
another program, it moves up to the next free port (up to 9 above the
configured one): the printed URL is the one to open. If all ten are taken,
the run carries on without it. After upgrading from a version before 0.6.0,
stop any dashboard that is still running: it has no `/api/ping`, so it is
never reused. Run `ouro web` to start it
by hand (see `ouro/agent-pipeline/README.md` for the full toolkit CLI).

## Keeping runs cheap

Most of a run's cost is context resent to many agents, not code. The plugin
cuts it by default; five levers are yours:

- **Light mode.** For a small fix the orchestrator offers Light: ticket,
  developer, one reviewer, PR. Full runs the whole flow above.
- **Quiet tests.** Set `test_command` to its quiet form and
  `test_affected_command` for the changed paths in `[project.stack]`. Agents
  run the affected tests while working and the full suite once, at the end.
- **Models per agent.** `[project.models]` sets the model each agent runs on.
  The automation tester and memory retrieval default to Haiku.
- **Tool schemas.** Every agent declares an explicit `tools:` list, so MCP
  servers your project connects do not load into subagents. Disable the ones
  the project does not use in its own settings.
- **Developer turn budget.** `[project.budgets]` sets `developer_turns`
  (default 35) and `developer_continuations` (default 4). The orchestrator
  passes the budget to the developer, which stops at a green checkpoint at 80%
  of it, writes `dev-progress.md` and reports `PARTIAL`. A fresh developer
  continues from that file; after the allowed continuations the run halts and
  asks you. `0` continuations halts on the first `PARTIAL`.
- **See where tokens go.** `ouro usage [--task KEY] [--session ID] [--json]`
  prints turns, context size, tool output and a weighted cost figure per agent
  (a relative figure, not billing). See `agent-pipeline/README.md`.

Agents share a file map (from the architect's design and the developer's
report) and a one-page context digest, so each starts from the files that
matter instead of searching. A bug-fix round reruns only the reviewer that
failed, at most twice.

## What's generic vs. what you fill in

- `ouro/agent-pipeline/` (the dashboard/CLI toolkit) and most skills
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
