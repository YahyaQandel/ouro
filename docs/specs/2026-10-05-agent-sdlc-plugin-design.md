# Agent SDLC pipeline as a personal Claude Code plugin

**Date:** 2026-10-05
**Status:** approved, ready for implementation plan
**Scope:** personal use only — one author, one machine, Claude Code only. No
other AI system, no team distribution, no marketplace polish.

## Problem

The Traken repo has grown two related but distinct systems that are useful on
their own project:

1. **`agent-pipeline/`** — a read-only dashboard/CLI that reconstructs a
   multi-agent pipeline's state from Claude Code's own subagent transcripts.
   Already generic (stdlib-only Python, no Traken paths or names), already
   documented as "drop it into any project," config lives entirely in
   `pipeline.toml`.
2. **The orchestration layer** — `.claude/agents/*.md` (7 agent definitions:
   orchestrator, product-owner, developer, architect-reviewer, manual-tester,
   automation-tester, uxdesigner) plus 8 supporting skills
   (`grilling`, `handoff`, `memory-retrieval`, `reflection`, `developing-traken`,
   `run-traken`, `traken-task-checklist`, plus the already-generic
   `code-review`, `diagnosing-bugs`, `tdd`, `to-spec`, `to-tickets`). This is
   the actual ticket→spec→code→review→test→PR workflow. Unlike the toolkit,
   this layer has Traken facts (ticket API, stack description, test/run
   commands, a Claude Design project URL, DoD checklist items) written
   directly into agent/skill prose rather than factored out.

Goal: make both layers installable into any future personal project in one
step, with project-specific facts supplied through config rather than by
hand-editing plugin source each time.

## Non-goals

- No support for Codex, Cursor, or any non-Claude-Code system.
- No team onboarding, no marketplace listing polish, no version-pinning
  ceremony beyond what the plugin system gives for free.
- No multi-AI translation of the workflow.
- No change to `agent-pipeline/`'s internals — it is vendored unchanged.
- Not adopting `mattpocock/skills`' `grill-me`/`grilling`. Evaluated directly
  (cloned and read): `grill-me` is a 7-line `disable-model-invocation` alias
  that calls a `grilling` skill; that `grilling` skill (28 lines) is a lighter
  version of the one Traken already has (55 lines) — Traken's version adds a
  5-question-per-round cap, an explicit fact-vs-decision split ("facts are
  your job, decisions are the user's"), and a structured
  `Decisions Made / Open Items / Ready for: /to-spec` handoff contract that
  `to-spec` and the `product-owner` agent depend on. Adopting the external
  version would be a downgrade. The behavior requested — interview the user
  before any spec gets written — **already exists**: `product-owner.md` line
  70 says "Do NOT proceed to stories until grilling is complete," and the
  orchestrator's step 1a always invokes `@product-owner` first. This spec
  only needs to **preserve** that gate through the port, not build it.

## Design

### 1. New repo: `~/code/claude-plugins/`

A personal plugin marketplace, one plugin inside it:

```
claude-plugins/
  .claude-plugin/
    marketplace.json
  agent-sdlc-pipeline/
    .claude-plugin/
      plugin.json
    agents/
      orchestrator.md
      product-owner.md
      developer.md
      architect-reviewer.md
      manual-tester.md
      automation-tester.md
      uxdesigner.md
    skills/
      grilling/
      handoff/
      memory-retrieval/
      reflection/
      project-conventions/      (was developing-traken)
      run-project/              (was run-traken)
      task-checklist/           (was traken-task-checklist)
      code-review/
      diagnosing-bugs/
      tdd/
      to-spec/
      to-tickets/
    agent-pipeline/              (toolkit, vendored unchanged)
    pipeline.example.toml        (extended, see below)
    README.md
```

`marketplace.json` and `plugin.json` are the minimal manifests Claude Code's
plugin system requires (name, version, entry points for `agents/` and
`skills/`) — no custom tooling beyond that.

### 2. Config: extend `pipeline.toml`

Every consuming project already has (or gets, via the toolkit's existing
install step) a `pipeline.toml`. It gains three new optional sections:

```toml
[project.tickets]
api_base = "https://traken.ai/api/v1"
token_file = "traken_api_token.txt"
auth_header = "Bearer"

[project.stack]
backend = "FastAPI + Jinja2 + htmx"
frontend = "React/TypeScript (Vite, TanStack Router, React Query, shadcn/ui)"
test_command = "pytest tests/ -v"
run_command = "traken serve"

[project.design]
url = ""   # e.g. a Claude Design project link; optional, no generic fallback

[project.checklist]
dod_items = ["changelog.d/ fragment", "help docs if user-facing", "API docs if endpoint changed"]
```

All four sections are optional. Agents are plain-text prompts, not code, so
"read config" means an explicit instruction: *"Before fetching a ticket,
read `[project.tickets]` from this project's `pipeline.toml`. If the section
or the file is absent, ask the user once for the ticket system and API
details, then proceed."* This degrade-and-ask pattern is applied everywhere
a hardcoded Traken fact is replaced — it mirrors the toolkit's existing
"generic defaults when `pipeline.toml` is absent" behavior, extended to the
prompt layer for the first time (no agent currently reads `pipeline.toml` at
all today; this is new, not copied).

`[project.design]` is called out separately because it has a real exception:
`uxdesigner.md` references a specific Claude Design project with no sensible
generic default. It becomes a required-or-ask field, never silently skipped.

### 3. Genericization — exact scope

Confirmed by direct grep against current file contents (not assumed):

| File | Traken-specific content found | Fix |
|---|---|---|
| `agents/orchestrator.md` (659 lines, 10 hits) | Traken API ticket-fetch instructions, a Claude Design project URL, PT-118/PT-172 used as prose examples of past failure modes | Replace fetch mechanics with `[project.tickets]` read; replace design URL with `[project.design]` read; keep the *lessons* from PT-118/PT-172 but strip the ticket numbers — generalize to "a past review found X" |
| `agents/product-owner.md` | DoD checklist specifics, ticket source | Read `[project.checklist]` / `[project.tickets]` |
| `agents/developer.md` | Stack description, `run-traken` skill reference | Read `[project.stack]`; reference renamed `run-project` skill |
| `agents/architect-reviewer.md` | Traken module conventions | Generalize or point at `project-conventions` skill |
| `agents/manual-tester.md` | Traken-specific test setup | Read `[project.stack].test_command` |
| `agents/automation-tester.md` | Same | Same |
| `agents/uxdesigner.md` | Hardcoded Claude Design project URL | Required `[project.design].url`, ask if absent |
| `skills/developing-traken` → `project-conventions` | Entirely Traken module conventions | Becomes a template skill: "read project conventions from `[project.stack]` and this project's own CLAUDE.md" |
| `skills/run-traken` → `run-project` | `traken serve`, Traken-specific run steps | Read `[project.stack].run_command`; generalize startup checks |
| `skills/traken-task-checklist` → `task-checklist` | Traken-specific DoD items (changelog.d/, help docs, API docs) | Read `[project.checklist].dod_items`, falling back to asking |
| `skills/handoff` (1 hit) | Example path `traken/module.py:line` | Replace with a generic placeholder path in the example |
| `skills/reflection` (1 hit) | "read the ticket from Traken API" | Read `[project.tickets]` |
| `skills/grilling`, `memory-retrieval`, `code-review`, `diagnosing-bugs`, `tdd`, `to-spec`, `to-tickets` | None found | Vendor unchanged |

### 4. Traken's own transition

Out of scope for this spec to execute automatically — left as a follow-up
once the plugin is installed and proven: Traken's `.claude/agents/` and the
8 project-coupled skills get removed from the repo in favor of installing
`agent-sdlc-pipeline` + filling in `pipeline.toml`'s new sections with
Traken's own values. Until that follow-up happens, Traken keeps running on
its current local copies — no behavior change to Traken from this spec
alone.

### 5. Testing / verification

There's no test suite for prose agents. Verification is: install the plugin
into a second, unrelated local project (or a scratch directory), fill in a
minimal `pipeline.toml`, and manually drive `@product-owner` through one
fake feature request far enough to see it (a) invoke grilling before writing
anything, and (b) pull ticket/stack facts from config rather than naming
Traken. That's a manual smoke test, not an automated one — called out
explicitly in the plan so it isn't silently skipped.

## Open items

None — all prior open questions (genericize vs. vendor, config file choice,
repo location, grill-me) were resolved with the user before this spec was
written.

## Ready for: implementation plan
