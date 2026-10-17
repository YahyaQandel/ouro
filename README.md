# yahya-personal-plugins

A personal Claude Code plugin marketplace.

## Install

```bash
claude plugin marketplace add ~/code/claude-plugins
claude plugin install agent-sdlc-pipeline
```

## Plugins

### agent-sdlc-pipeline

Multi-agent SDLC pipeline — ticket → spec → code → review → test → PR — with a live read-only dashboard (`agent-pipeline/`) showing what each agent is doing in real time.

Seven agents (`orchestrator`, `product-owner`, `uxdesigner`, `developer`, `architect-reviewer`, `manual-tester`, `automation-tester`) take a feature from a ticket through to an opened PR, enforcing gates at every handoff: a spec the user approves, a design the architect signs off on before code is written, acceptance-criteria-to-test traceability the architect independently verifies (not taken on the developer's word), and an independent review of the PR from a fresh session once it's open.

Fully generic — no project names, paths, or stack assumptions baked in. Every project using it gets its own `pipeline.toml` (copy `agent-sdlc-pipeline/pipeline.example.toml`) for its ticket system, stack, design-system project, and Definition of Done, plus its own `CLAUDE.md` for anything that's project policy rather than pipeline mechanism — branch/worktree conventions, commit rules, or local variations on the gates above.

See [`agent-sdlc-pipeline/README.md`](agent-sdlc-pipeline/README.md) for full setup and usage, and [`agent-sdlc-pipeline/agent-pipeline/README.md`](agent-sdlc-pipeline/agent-pipeline/README.md) for the dashboard/CLI toolkit.
