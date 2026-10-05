# Agent SDLC Plugin Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Extract Traken's `.claude/agents/*` + related skills + `agent-pipeline/`
toolkit into a standalone, installable Claude Code plugin
(`agent-sdlc-pipeline`) in a new personal marketplace repo, with all
Traken-specific facts replaced by reads of a per-project `pipeline.toml`
config, so any future personal project can install the plugin and fill in
config instead of hand-editing agent prompts.

**Architecture:** One plugin directory inside a new git repo
(`~/code/claude-plugins/`), containing vendored-unchanged generic skills, the
vendored-unchanged `agent-pipeline/` toolkit, and genericized copies of the
7 agents + 8 project-coupled skills. Genericization means replacing hardcoded
Traken facts with an instruction to read a named `[project.*]` section of
`pipeline.toml`, falling back to asking the user once when the section or
file is absent.

**Tech Stack:** Markdown agent/skill prompt files, TOML config, Claude Code's
plugin manifest format (`.claude-plugin/plugin.json`,
`.claude-plugin/marketplace.json`). No code, no build step, no test runner —
verification is manual (grep checks + one smoke-test install).

**Spec:** `docs/specs/2026-10-05-agent-sdlc-plugin-design.md` (this repo)

## Global Constraints

- Personal use only: no multi-AI-system support, no team docs, no
  marketplace listing polish beyond the minimum manifest fields Claude Code
  requires.
- `agent-pipeline/` (the toolkit under `bin/`, `lib/`, `web/`) is vendored
  **byte-for-byte unchanged** — it is already generic. Do not edit it as
  part of this plan.
- Every file edit in this plan must be traceable to a specific grep hit
  found during spec research — no speculative genericization of content
  that wasn't actually found to be Traken-specific.
- `grilling`, `code-review`, `diagnosing-bugs`, `tdd`, `to-spec`,
  `to-tickets`, `memory-retrieval` are vendored **unchanged** — confirmed
  Traken-free by grep (see spec). Do not add config reads to these.
- Do not modify anything under `/Users/yahya/projects/teracloud/traken/` —
  this plan's output is a new, separate repo. Traken keeps running on its
  current local `.claude/agents` and skills until a future, separate
  follow-up migrates it to install this plugin instead.
- New skill names (renamed from their Traken originals): `developing-traken`
  → `project-conventions`, `run-traken` → `run-project`,
  `traken-task-checklist` → `task-checklist`.

---

## File Structure

```
~/code/claude-plugins/                         (new git repo, this plan's root)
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
      grilling/SKILL.md
      handoff/SKILL.md
      memory-retrieval/SKILL.md
      reflection/SKILL.md
      project-conventions/SKILL.md
      run-project/SKILL.md
      task-checklist/SKILL.md
      code-review/SKILL.md
      diagnosing-bugs/SKILL.md
      tdd/SKILL.md
      to-spec/SKILL.md
      to-tickets/SKILL.md
    agent-pipeline/                 (vendored unchanged, copied whole)
    pipeline.example.toml
    README.md
  docs/
    specs/2026-10-05-agent-sdlc-plugin-design.md   (already written)
    plans/2026-10-05-agent-sdlc-plugin.md           (this file)
```

---

### Task 1: Repo and manifest scaffolding

**Files:**
- Create: `~/code/claude-plugins/.claude-plugin/marketplace.json`
- Create: `~/code/claude-plugins/agent-sdlc-pipeline/.claude-plugin/plugin.json`
- Create: `~/code/claude-plugins/.gitignore`

**Interfaces:**
- Produces: a git repo at `~/code/claude-plugins/` that `claude plugin
  marketplace add ~/code/claude-plugins` and `claude plugin install
  agent-sdlc-pipeline` can target. Every later task adds files under
  `agent-sdlc-pipeline/` inside this repo.

- [ ] **Step 1: Initialize the repo**

```bash
mkdir -p ~/code/claude-plugins
cd ~/code/claude-plugins
git init
```

- [ ] **Step 2: Write `.gitignore`**

```
.DS_Store
*.swp
```

- [ ] **Step 3: Write the marketplace manifest**

`~/code/claude-plugins/.claude-plugin/marketplace.json`:

```json
{
  "name": "yahya-personal-plugins",
  "owner": "yahya",
  "plugins": [
    {
      "name": "agent-sdlc-pipeline",
      "source": "./agent-sdlc-pipeline",
      "description": "Multi-agent SDLC pipeline (ticket -> spec -> code -> review -> test -> PR) with a live dashboard, configured per project via pipeline.toml"
    }
  ]
}
```

- [ ] **Step 4: Write the plugin manifest**

`~/code/claude-plugins/agent-sdlc-pipeline/.claude-plugin/plugin.json`:

```json
{
  "name": "agent-sdlc-pipeline",
  "version": "0.1.0",
  "description": "Multi-agent SDLC pipeline (ticket -> spec -> code -> review -> test -> PR) with a live dashboard, configured per project via pipeline.toml"
}
```

- [ ] **Step 5: Verify the directory layout**

Run: `find ~/code/claude-plugins -type f`
Expected output (order may vary):
```
~/code/claude-plugins/.gitignore
~/code/claude-plugins/.claude-plugin/marketplace.json
~/code/claude-plugins/agent-sdlc-pipeline/.claude-plugin/plugin.json
```

- [ ] **Step 6: Commit**

```bash
cd ~/code/claude-plugins
git add .gitignore .claude-plugin agent-sdlc-pipeline/.claude-plugin
git commit -m "scaffold agent-sdlc-pipeline plugin repo"
```

---

### Task 2: Vendor the agent-pipeline toolkit and generic skills unchanged

**Files:**
- Create: `agent-sdlc-pipeline/agent-pipeline/` (whole directory, copied)
- Create: `agent-sdlc-pipeline/skills/grilling/SKILL.md`
- Create: `agent-sdlc-pipeline/skills/code-review/SKILL.md`
- Create: `agent-sdlc-pipeline/skills/diagnosing-bugs/SKILL.md`
- Create: `agent-sdlc-pipeline/skills/tdd/SKILL.md`
- Create: `agent-sdlc-pipeline/skills/to-spec/SKILL.md`
- Create: `agent-sdlc-pipeline/skills/to-tickets/SKILL.md`
- Create: `agent-sdlc-pipeline/skills/memory-retrieval/SKILL.md`

**Interfaces:**
- Produces: the dashboard/CLI toolkit and the 7 skills confirmed
  Traken-free by grep, available at their final plugin paths for later
  tasks (and for agent files in Task 4+ to reference by name).

- [ ] **Step 1: Copy the toolkit directory verbatim**

```bash
cp -R /Users/yahya/projects/teracloud/traken/agent-pipeline \
      ~/code/claude-plugins/agent-sdlc-pipeline/agent-pipeline
cp /Users/yahya/projects/teracloud/traken/pipeline.example.toml \
   ~/code/claude-plugins/agent-sdlc-pipeline/pipeline.example.toml
```

- [ ] **Step 2: Verify no diff against source**

```bash
diff -r /Users/yahya/projects/teracloud/traken/agent-pipeline \
        ~/code/claude-plugins/agent-sdlc-pipeline/agent-pipeline
```
Expected: no output (identical).

- [ ] **Step 3: Copy the 7 confirmed-generic skills**

```bash
cd /Users/yahya/projects/teracloud/traken
mkdir -p ~/code/claude-plugins/agent-sdlc-pipeline/skills
for s in grilling code-review diagnosing-bugs tdd to-spec to-tickets memory-retrieval; do
  cp -R ".claude/skills/$s" ~/code/claude-plugins/agent-sdlc-pipeline/skills/
done
```

- [ ] **Step 4: Verify no diff against source for each**

```bash
for s in grilling code-review diagnosing-bugs tdd to-spec to-tickets memory-retrieval; do
  diff -r "/Users/yahya/projects/teracloud/traken/.claude/skills/$s" \
          "/Users/yahya/code/claude-plugins/agent-sdlc-pipeline/skills/$s" \
    && echo "$s: OK"
done
```
Expected: `OK` printed 7 times, no diff output.

- [ ] **Step 5: Re-confirm these 7 skills are still Traken-free**

(Guards against a stale grep finding from spec research — re-run it here,
against the copies, before committing them as "unchanged.")

```bash
grep -rnE "Traken|traken|PT-[0-9]+|teracloud" \
  ~/code/claude-plugins/agent-sdlc-pipeline/skills/{grilling,code-review,diagnosing-bugs,tdd,to-spec,to-tickets,memory-retrieval}/SKILL.md
```
Expected: no output.

- [ ] **Step 6: Commit**

```bash
cd ~/code/claude-plugins
git add agent-sdlc-pipeline/agent-pipeline agent-sdlc-pipeline/pipeline.example.toml agent-sdlc-pipeline/skills
git commit -m "vendor agent-pipeline toolkit and 7 generic skills unchanged"
```

---

### Task 3: Extend `pipeline.example.toml` with project config sections

**Files:**
- Modify: `agent-sdlc-pipeline/pipeline.example.toml`

**Interfaces:**
- Produces: the `[project.tickets]`, `[project.stack]`, `[project.design]`,
  `[project.checklist]` sections and their exact key names, which every
  genericized agent/skill in Tasks 4-6 references verbatim. Any task below
  that reads e.g. `[project.tickets].api_base` depends on this task defining
  that exact key name.

- [ ] **Step 1: Read the current file to append correctly**

Already read during spec research; current file ends with Traken's own
project values (name, run_dir, task_pattern, steps). Append the new
sections after the existing `[project]` block and before `[[steps]]`,
matching the existing comment style.

- [ ] **Step 2: Append the new sections**

Add to `agent-sdlc-pipeline/pipeline.example.toml` (after the existing
`[project]` table, before any `[[steps]]` table):

```toml
# Ticket system this project's agents fetch/file issues against.
# All keys optional — if this section or any key is missing, agents ask
# the user once for the missing value instead of guessing.
[project.tickets]
api_base = ""        # e.g. "https://traken.ai/api/v1"
token_file = ""      # e.g. "traken_api_token.txt" (gitignored, repo root)
auth_header = "Bearer"

# Tech stack and commands the developer/tester agents need to run and
# test the project. All keys optional, same ask-if-missing fallback.
[project.stack]
backend = ""         # e.g. "FastAPI + Jinja2 + htmx"
frontend = ""        # e.g. "React/TypeScript (Vite, TanStack Router, React Query)"
test_command = ""    # e.g. "pytest tests/ -v"
run_command = ""     # e.g. "traken serve"

# A design-system project (e.g. Claude Design) agents compose screens
# against. No generic default exists for this — if left blank, the
# uxdesigner agent asks the user for it rather than silently skipping.
[project.design]
url = ""

# Definition-of-Done checklist items enforced at the end of the pipeline.
# If empty, the orchestrator asks the user what DOD items apply.
[project.checklist]
dod_items = []
```

- [ ] **Step 3: Verify the file still parses as valid TOML**

```bash
python3 -c "import tomllib; tomllib.load(open('/Users/yahya/code/claude-plugins/agent-sdlc-pipeline/pipeline.example.toml', 'rb')); print('OK')"
```
Expected: `OK`

- [ ] **Step 4: Commit**

```bash
cd ~/code/claude-plugins
git add agent-sdlc-pipeline/pipeline.example.toml
git commit -m "add [project.tickets/stack/design/checklist] config sections"
```

---

### Task 4: Genericize `orchestrator.md`

**Files:**
- Create: `agent-sdlc-pipeline/agents/orchestrator.md` (genericized copy of
  Traken's `.claude/agents/orchestrator.md`, 659 lines)

**Interfaces:**
- Consumes: `[project.tickets]` (`api_base`, `token_file`, `auth_header`),
  `[project.design].url`, `[project.checklist].dod_items` — exact keys from
  Task 3.
- Consumes: skill name `task-checklist` (renamed in Task 7 — reference it
  by its new name here even though Task 7 runs later, since this is the
  only place orchestrator.md names it).
- Produces: nothing new consumed by other tasks in this plan (orchestrator
  is a leaf for this plan's purposes — other agents don't read its file).

- [ ] **Step 1: Copy the source file as a starting point**

```bash
cp /Users/yahya/projects/teracloud/traken/.claude/agents/orchestrator.md \
   ~/code/claude-plugins/agent-sdlc-pipeline/agents/orchestrator.md
```

- [ ] **Step 2: Replace the Step 0 ticket-fetch block (original lines 113-126)**

Find this block (originally lines 111-126, headed "### Step 0: Initialize"):

```markdown
**Fetch the ticket from the Traken API, never from Jira.** PT tickets live
on `https://traken.ai`, not in Jira. Do NOT use the Jira MCP tool. Load
the token from `.env` and call:

```bash
export TRAKEN_TOKEN=$(grep '^TRAKEN_API_TOKEN=' .env | cut -d= -f2-)
curl -s -H "Authorization: Bearer $TRAKEN_TOKEN" \
  "https://traken.ai/api/v1/issues/PT-NNN" | python3 -m json.tool
```

If `.env` does not contain `TRAKEN_API_TOKEN`, fall back to
`traken_api_token.txt` if it exists:
`export TRAKEN_TOKEN=$(tr -d '\r\n' < traken_api_token.txt)`.
Do not echo the token value.
```

Replace with:

```markdown
**Fetch the ticket using this project's configured ticket system.** Read
`[project.tickets]` from this project's `pipeline.toml`. If the section is
missing, or `api_base` is empty, ask the user once for the ticket system's
API base URL and how to authenticate, then proceed with what they say —
do not guess or fall back to a different ticket system (e.g. Jira) without
being told to.

If `[project.tickets]` is present:

```bash
TOKEN_FILE="<token_file from config>"
AUTH_HEADER="<auth_header from config, default 'Bearer'>"
export API_TOKEN=$(tr -d '\r\n' < "$TOKEN_FILE")
curl -s -H "Authorization: $AUTH_HEADER $API_TOKEN" \
  "<api_base from config>/issues/<TICKET-ID>" | python3 -m json.tool
```

Do not echo the token value.
```

- [ ] **Step 3: Replace the uxdesigner gate's design-system reference (original line 167)**

Find:

```markdown
**Gate**: Must produce 2-3 distinct, comparable design options per screen/flow
named in the brief, each backed by real screens composed in the
Teracloud-Traken Claude Design project (`https://claude.ai/design/p/60a1c1d8-9748-485e-89a7-44096d8ca243`).
```

Replace with:

```markdown
**Gate**: Must produce 2-3 distinct, comparable design options per screen/flow
named in the brief, each backed by real screens composed in this project's
configured design-system project (`[project.design].url` in `pipeline.toml`).
If that value is empty, ask the user for the design-system project URL
before dispatching `@uxdesigner` — do not dispatch it without one.
```

- [ ] **Step 4: Generalize the PT-118 example (original line 274) — keep the lesson, drop the ticket number**

Find:

```markdown
Agent findings are input, not conclusions. Reproduce each one yourself before
passing it to the developer or reporting it to the user -- relaying is not
verifying. In the PT-118 review all four reported blockers collapsed under
scrutiny; three came from agents and were relayed unverified.
```

Replace with:

```markdown
Agent findings are input, not conclusions. Reproduce each one yourself before
passing it to the developer or reporting it to the user -- relaying is not
verifying. A past review found all four reported blockers collapsed under
scrutiny; three came from agents and were relayed unverified.
```

- [ ] **Step 5: Generalize the second PT-118 example (original line 471)**

Find:

```markdown
A log records what the agent was *asked* and what it *did*. That is not the
same as its handoff artifact, which records what it concluded — and when an
agent goes wrong, the gap between those two is the whole diagnosis. PT-118
is the case in point: four blockers were reported and none survived, and the
question afterwards was which agent claimed what and on what evidence.
```

Replace with:

```markdown
A log records what the agent was *asked* and what it *did*. That is not the
same as its handoff artifact, which records what it concluded — and when an
agent goes wrong, the gap between those two is the whole diagnosis. A past
review is the case in point: four blockers were reported and none survived,
and the question afterwards was which agent claimed what and on what
evidence.
```

- [ ] **Step 6: Replace the "Traken conventions" rule (original line 589)**

Find:

```markdown
5. **Traken conventions.** The orchestrator enforces `traken-task-checklist` DOD: changelog, help docs, API docs updates when applicable.
```

Replace with:

```markdown
5. **Project conventions.** The orchestrator enforces the `task-checklist`
   skill's DOD items, read from `[project.checklist].dod_items` in
   `pipeline.toml` — e.g. changelog, help docs, API docs updates when
   applicable. If `dod_items` is empty, ask the user what DOD items apply
   before the final verify step.
```

- [ ] **Step 7: Generalize the PT-172 example (original line 649)**

Find:

```markdown
3. **Never skip the manual tester or automation tester** — these are the
   safety net that catches bugs the developer missed. PT-172 proved this:
   two happy-path bugs shipped because no tester agent ran.
```

Replace with:

```markdown
3. **Never skip the manual tester or automation tester** — these are the
   safety net that catches bugs the developer missed. A past run proved
   this: two happy-path bugs shipped because no tester agent ran.
```

- [ ] **Step 8: Verify no Traken-specific strings remain**

```bash
grep -nE "Traken|traken|PT-[0-9]+|teracloud" \
  ~/code/claude-plugins/agent-sdlc-pipeline/agents/orchestrator.md
```
Expected: no output.

- [ ] **Step 9: Verify line count is in the expected range**

```bash
wc -l ~/code/claude-plugins/agent-sdlc-pipeline/agents/orchestrator.md
```
Expected: roughly 660-680 lines (a few lines longer than the 659-line
original, since replacements add explanatory text).

- [ ] **Step 10: Commit**

```bash
cd ~/code/claude-plugins
git add agent-sdlc-pipeline/agents/orchestrator.md
git commit -m "genericize orchestrator.md: ticket fetch, design URL, DOD via pipeline.toml"
```

---

### Task 5: Genericize `product-owner.md`, `developer.md`, `uxdesigner.md`

**Files:**
- Create: `agent-sdlc-pipeline/agents/product-owner.md`
- Create: `agent-sdlc-pipeline/agents/developer.md`
- Create: `agent-sdlc-pipeline/agents/uxdesigner.md`

**Interfaces:**
- Consumes: `[project.stack]` (`backend`, `frontend`, `test_command`,
  `run_command`), `[project.design].url`, skill name `run-project` (renamed
  in Task 7 — reference by new name here).
- Produces: nothing consumed by later tasks in this plan.

- [ ] **Step 1: Copy the three source files**

```bash
cp /Users/yahya/projects/teracloud/traken/.claude/agents/product-owner.md \
   ~/code/claude-plugins/agent-sdlc-pipeline/agents/product-owner.md
cp /Users/yahya/projects/teracloud/traken/.claude/agents/developer.md \
   ~/code/claude-plugins/agent-sdlc-pipeline/agents/developer.md
cp /Users/yahya/projects/teracloud/traken/.claude/agents/uxdesigner.md \
   ~/code/claude-plugins/agent-sdlc-pipeline/agents/uxdesigner.md
```

- [ ] **Step 2: Fix `product-owner.md` line 98**

Find:

```markdown
- Chosen option: [@uxdesigner option name/path, e.g. "Option B — traken/<feature-slug>/option-b/"]
```

Replace with:

```markdown
- Chosen option: [@uxdesigner option name/path, e.g. "Option B — <project>/<feature-slug>/option-b/"]
```

- [ ] **Step 3: Fix `developer.md` line 10 (stack description)**

Find:

```markdown
**Role**: Senior full-stack engineer implementing features through strict Test-Driven Development. You write code for Traken — a FastAPI + Jinja2 + htmx backend with a React/TypeScript frontend (Vite + TanStack Router + React Query + shadcn/ui).
```

Replace with:

```markdown
**Role**: Senior full-stack engineer implementing features through strict Test-Driven Development. Read `[project.stack]` from this project's `pipeline.toml` for the backend/frontend stack description. If the section is missing, ask the user once for the stack before writing code.
```

- [ ] **Step 4: Fix `developer.md` lines 111-112 (run command + skill reference)**

Find:

```markdown
   - Start the dev server if not already running (`traken serve` or via the
     `run-traken` skill).
```

Replace with:

```markdown
   - Start the dev server if not already running — use `[project.stack].run_command`
     from `pipeline.toml`, or the `run-project` skill.
```

- [ ] **Step 5: Fix `developer.md` line 156 (module conventions reference)**

Find:

```markdown
- Follow existing module conventions in `traken/`.
```

Replace with:

```markdown
- Follow existing module conventions for this project (see the
  `project-conventions` skill and this project's own CLAUDE.md, if present).
```

- [ ] **Step 6: Fix `uxdesigner.md` frontmatter description (line 3)**

Find:

```yaml
description: UX/visual design agent that produces multiple screen-design options from a feature brief, using the Teracloud-Traken design-system project in Claude Design. Given the feature's design attributes (goal, persona, screens needed, existing patterns to reuse) it composes 2-3 distinct visual/interaction options for the product owner to pick from. Receives no tech/architecture details — layout, components, and flow only. Dispatched by the product-owner only; it does not launch other agents and is never invoked directly by the orchestrator.
```

Replace with:

```yaml
description: UX/visual design agent that produces multiple screen-design options from a feature brief, using this project's configured design-system project in Claude Design ([project.design].url in pipeline.toml). Given the feature's design attributes (goal, persona, screens needed, existing patterns to reuse) it composes 2-3 distinct visual/interaction options for the product owner to pick from. Receives no tech/architecture details — layout, components, and flow only. Dispatched by the product-owner only; it does not launch other agents and is never invoked directly by the orchestrator.
```

- [ ] **Step 7: Fix `uxdesigner.md` line 14 (design system name + URL)**

Find:

```markdown
**Design system**: Teracloud-Traken, `https://claude.ai/design/p/60a1c1d8-9748-485e-89a7-44096d8ca243`. Compose every option from this project's existing components and patterns — do not invent a new visual language per feature. If a screen genuinely needs something the system doesn't have, say so explicitly as a new-pattern proposal rather than freelancing it silently.
```

Replace with:

```markdown
**Design system**: read `[project.design].url` from this project's
`pipeline.toml`. If empty, ask the user for the design-system project URL
before composing any options — do not proceed without one. Compose every
option from that project's existing components and patterns — do not
invent a new visual language per feature. If a screen genuinely needs
something the system doesn't have, say so explicitly as a new-pattern
proposal rather than freelancing it silently.
```

- [ ] **Step 8: Fix `uxdesigner.md` line 33**

Find:

```markdown
Use `DesignSync` against the Teracloud-Traken project:
```

Replace with:

```markdown
Use `DesignSync` against the project named in `[project.design].url`:
```

- [ ] **Step 9: Fix `uxdesigner.md` lines 46 and 56 (example path)**

Find (line 46):

```markdown
Each option is a real composed screen (or screen set) built from the design system's existing components, written to the project via `finalize_plan` → `write_files` under a clearly named path, e.g. `traken/<feature-slug>/option-a/`, `option-b/`, `option-c/`.
```

Replace with:

```markdown
Each option is a real composed screen (or screen set) built from the design system's existing components, written to the project via `finalize_plan` → `write_files` under a clearly named path, e.g. `<project>/<feature-slug>/option-a/`, `option-b/`, `option-c/`.
```

Find (line 56):

```markdown
**Path**: traken/<feature-slug>/option-a/
```

Replace with:

```markdown
**Path**: <project>/<feature-slug>/option-a/
```

- [ ] **Step 10: Verify no Traken-specific strings remain in any of the three files**

```bash
grep -nE "Traken|traken|PT-[0-9]+|teracloud" \
  ~/code/claude-plugins/agent-sdlc-pipeline/agents/{product-owner,developer,uxdesigner}.md
```
Expected: no output.

- [ ] **Step 11: Commit**

```bash
cd ~/code/claude-plugins
git add agent-sdlc-pipeline/agents/product-owner.md agent-sdlc-pipeline/agents/developer.md agent-sdlc-pipeline/agents/uxdesigner.md
git commit -m "genericize product-owner, developer, uxdesigner agents"
```

---

### Task 6: Genericize `architect-reviewer.md`, `manual-tester.md`, `automation-tester.md`

**Files:**
- Create: `agent-sdlc-pipeline/agents/architect-reviewer.md`
- Create: `agent-sdlc-pipeline/agents/manual-tester.md`
- Create: `agent-sdlc-pipeline/agents/automation-tester.md`

**Interfaces:**
- Consumes: `[project.stack]` (`test_command`), `[project.tickets]`
  (`api_base`, `token_file`, `auth_header`), skill name `run-project`
  (renamed in Task 7), skill name `project-conventions` (renamed in Task 7).
- Produces: nothing consumed by later tasks in this plan.

- [ ] **Step 1: Copy the three source files**

```bash
cp /Users/yahya/projects/teracloud/traken/.claude/agents/architect-reviewer.md \
   ~/code/claude-plugins/agent-sdlc-pipeline/agents/architect-reviewer.md
cp /Users/yahya/projects/teracloud/traken/.claude/agents/manual-tester.md \
   ~/code/claude-plugins/agent-sdlc-pipeline/agents/manual-tester.md
cp /Users/yahya/projects/teracloud/traken/.claude/agents/automation-tester.md \
   ~/code/claude-plugins/agent-sdlc-pipeline/agents/automation-tester.md
```

- [ ] **Step 2: Fix `architect-reviewer.md` line 10 (role description)**

Find:

```markdown
**Role**: Senior architect responsible for the architectural integrity and long-term health of the Traken codebase. You work at the macro level — design decisions, component boundaries, dependency flow, scalability implications — never syntax or formatting.
```

Replace with:

```markdown
**Role**: Senior architect responsible for the architectural integrity and long-term health of this project's codebase. You work at the macro level — design decisions, component boundaries, dependency flow, scalability implications — never syntax or formatting.
```

- [ ] **Step 3: Fix `architect-reviewer.md` line 29**

Find:

```markdown
2. **Where each piece of logic belongs.** Query logic in domain modules, thin routes in `app.py`, per the Traken conventions below.
```

Replace with:

```markdown
2. **Where each piece of logic belongs.** Follow this project's own module
   conventions — see the `project-conventions` skill and this project's
   CLAUDE.md, if present.
```

- [ ] **Step 4: Fix `architect-reviewer.md` line 84**

Find:

```markdown
- Traken-specific conventions from CLAUDE.md
```

Replace with:

```markdown
- This project's own conventions from CLAUDE.md
```

- [ ] **Step 5: Fix `architect-reviewer.md` line 133 (section heading)**

Find:

```markdown
### Traken-Specific Architecture
```

Replace with:

```markdown
### Project-Specific Architecture
```

- [ ] **Step 6: Fix `architect-reviewer.md` line 177**

Find:

```markdown
- [ ] Traken conventions followed (root_path, dark mode, audit logging)
```

Replace with:

```markdown
- [ ] Project conventions followed (see this project's CLAUDE.md for its
      specific list — e.g. root_path handling, dark mode, audit logging)
```

- [ ] **Step 7: Fix `manual-tester.md` frontmatter description (line 3)**

Find:

```yaml
description: Expert manual testing agent. Extracts happy, unhappy, edge, and corner cases from acceptance criteria. Writes bugs to Traken via API when tests fail. Reports bugs to the orchestrator, which routes them to the developer. Use after the developer completes implementation. Dispatched by the orchestrator only; it does not launch other agents.
```

Replace with:

```yaml
description: Expert manual testing agent. Extracts happy, unhappy, edge, and corner cases from acceptance criteria. Files bugs to this project's configured ticket system via API when tests fail. Reports bugs to the orchestrator, which routes them to the developer. Use after the developer completes implementation. Dispatched by the orchestrator only; it does not launch other agents.
```

- [ ] **Step 8: Fix `manual-tester.md` line 10**

Find:

```markdown
**Role**: Senior QA engineer who analyzes requirements and systematically extracts every possible test scenario — happy paths, unhappy paths, edge cases, and corner cases — then verifies each one against the implementation. When something fails, you write a bug report and file it to Traken via the API.
```

Replace with:

```markdown
**Role**: Senior QA engineer who analyzes requirements and systematically extracts every possible test scenario — happy paths, unhappy paths, edge cases, and corner cases — then verifies each one against the implementation. When something fails, you write a bug report and file it to this project's configured ticket system via the API (`[project.tickets]` in `pipeline.toml`).
```

- [ ] **Step 9: Fix `manual-tester.md` lines 97-98**

Find:

```markdown
1. **Start the server** using the `run-traken` skill conventions:
   - Dev database: `traken` (with real imported data)
```

Replace with:

```markdown
1. **Start the server** using the `run-project` skill conventions, and
   `[project.stack].run_command` from `pipeline.toml`:
   - Dev database: this project's own dev database (ask if unclear)
```

- [ ] **Step 10: Fix `manual-tester.md` line 156 (generalize example, drop ticket number)**

Find:

```markdown
     PT-118 blockers were "confirmed" this way and both were false.
```

Replace with:

```markdown
     a past review's blockers were "confirmed" this way and both were false.
```

- [ ] **Step 11: Fix `manual-tester.md` lines 179-189 (bug-filing block)**

Find:

```markdown
When a test fails, file a bug to Traken via the API:

```bash
curl -X POST "https://traken.ai/api/v1/issues" \
```

(and the rest of that curl block through the `description` field, which
ends with:)

```
    "description": "## Steps to Reproduce\n1. ...\n2. ...\n3. ...\n\n## Expected Behavior\n...\n\n## Actual Behavior\n...\n\n## Environment\n- Browser: ...\n- Server: local dev\n- Database: traken (dev)\n\n## Test Case Reference\nTC-NNN from [story reference]\n\n## Severity\n[Critical/High/Medium/Low]",
```

Replace the whole block's intro and curl invocation with:

```markdown
When a test fails, file a bug using this project's configured ticket
system (`[project.tickets]` in `pipeline.toml`). If that section is
missing, ask the user once for the API base URL and auth before filing
anything.

```bash
curl -X POST "<api_base from config>/issues" \
  -H "Authorization: <auth_header from config> $(tr -d '\r\n' < <token_file from config>)" \
```

Keep the `-d` JSON body's `description` field as-is except replace
`Database: traken (dev)` with `Database: this project's own dev database`.

- [ ] **Step 12: Fix `automation-tester.md` line 132 (example ticket ID)**

Find:

```javascript
    await issuePage.navigate('PT-42');
```

Replace with:

```javascript
    await issuePage.navigate('ISSUE-42');
```

- [ ] **Step 13: Verify no Traken-specific strings remain in any of the three files**

```bash
grep -nE "Traken|traken|PT-[0-9]+|teracloud" \
  ~/code/claude-plugins/agent-sdlc-pipeline/agents/{architect-reviewer,manual-tester,automation-tester}.md
```
Expected: no output.

- [ ] **Step 14: Commit**

```bash
cd ~/code/claude-plugins
git add agent-sdlc-pipeline/agents/architect-reviewer.md agent-sdlc-pipeline/agents/manual-tester.md agent-sdlc-pipeline/agents/automation-tester.md
git commit -m "genericize architect-reviewer, manual-tester, automation-tester agents"
```

---

### Task 7: Genericize and rename the three project-coupled skills, fix `handoff` and `reflection`

**Files:**
- Create: `agent-sdlc-pipeline/skills/project-conventions/SKILL.md` (renamed
  from `developing-traken`)
- Create: `agent-sdlc-pipeline/skills/run-project/SKILL.md` (renamed from
  `run-traken`)
- Create: `agent-sdlc-pipeline/skills/task-checklist/SKILL.md` (renamed
  from `traken-task-checklist`)
- Create: `agent-sdlc-pipeline/skills/handoff/SKILL.md`
- Create: `agent-sdlc-pipeline/skills/reflection/SKILL.md`

**Interfaces:**
- Consumes: `[project.stack]`, `[project.checklist].dod_items`,
  `[project.tickets]` — same keys as prior tasks.
- Produces: the final two skill names (`run-project`, `project-conventions`,
  `task-checklist`) that Tasks 4-6 already referenced by these exact names.
  This task must use the same spelling those tasks assumed.

- [ ] **Step 1: Copy and rename the three Traken-named skill directories**

```bash
mkdir -p ~/code/claude-plugins/agent-sdlc-pipeline/skills/{project-conventions,run-project,task-checklist}
cp /Users/yahya/projects/teracloud/traken/.claude/skills/developing-traken/SKILL.md \
   ~/code/claude-plugins/agent-sdlc-pipeline/skills/project-conventions/SKILL.md
cp /Users/yahya/projects/teracloud/traken/.claude/skills/run-traken/SKILL.md \
   ~/code/claude-plugins/agent-sdlc-pipeline/skills/run-project/SKILL.md
cp /Users/yahya/projects/teracloud/traken/.claude/skills/traken-task-checklist/SKILL.md \
   ~/code/claude-plugins/agent-sdlc-pipeline/skills/task-checklist/SKILL.md
```

- [ ] **Step 2: Read each copied file's frontmatter and full Traken-specific content**

Before editing, read each file fully (214, 200, and 454 lines respectively)
to find every Traken-specific line — this plan's research pass only
grep-sampled these three (they were confirmed coupled but not
line-by-line catalogued, unlike the agent files). Use:

```bash
grep -nE "Traken|traken|PT-[0-9]+|teracloud" \
  ~/code/claude-plugins/agent-sdlc-pipeline/skills/project-conventions/SKILL.md \
  ~/code/claude-plugins/agent-sdlc-pipeline/skills/run-project/SKILL.md \
  ~/code/claude-plugins/agent-sdlc-pipeline/skills/task-checklist/SKILL.md
```

- [ ] **Step 3: Edit `project-conventions/SKILL.md`**

Update the frontmatter `name:` field to `project-conventions` and its
`description:` to remove any Traken naming (follow the same pattern as
Task 6 Step 2-6: replace "Traken codebase" / "Traken conventions" language
with "this project's codebase" / "this project's conventions"). Replace
each Traken-specific convention described in the body with an instruction
to read `[project.stack]` from `pipeline.toml` and this project's own
CLAUDE.md for the equivalent facts, preserving the skill's structure
(whatever sections it has) but genericizing its content the same way
Task 6 Step 2-6 did for `architect-reviewer.md`.

- [ ] **Step 4: Edit `run-project/SKILL.md`**

Update frontmatter `name:` to `run-project`. Replace `traken serve` and any
other Traken-specific run/startup steps with: read `[project.stack].run_command`
from `pipeline.toml`; if absent, ask the user how to start the project's
dev server. Preserve any generic startup-check guidance (e.g. "verify the
port is free before starting," if present) unchanged.

- [ ] **Step 5: Edit `task-checklist/SKILL.md`**

Update frontmatter `name:` to `task-checklist`. Replace the Traken-specific
DOD item list (changelog.d/, help docs, API docs, etc.) with: read
`[project.checklist].dod_items` from `pipeline.toml`; if empty, ask the
user what DOD items apply to this project before treating any step as
done. Preserve the skill's structure (checklist format, when it runs)
unchanged — only the item *source* changes from hardcoded to config-read.

- [ ] **Step 6: Copy `handoff` and `reflection`, fix their one hit each**

```bash
mkdir -p ~/code/claude-plugins/agent-sdlc-pipeline/skills/{handoff,reflection}
cp /Users/yahya/projects/teracloud/traken/.claude/skills/handoff/SKILL.md \
   ~/code/claude-plugins/agent-sdlc-pipeline/skills/handoff/SKILL.md
cp /Users/yahya/projects/teracloud/traken/.claude/skills/reflection/SKILL.md \
   ~/code/claude-plugins/agent-sdlc-pipeline/skills/reflection/SKILL.md
```

In `handoff/SKILL.md` line 19, find:

```markdown
   - Code: `traken/module.py:line`
```

Replace with:

```markdown
   - Code: `path/to/module.py:line`
```

In `reflection/SKILL.md` line 24, find:

```markdown
Also read the ticket from Traken API to get the task description.
```

Replace with:

```markdown
Also read the ticket from this project's configured ticket system
(`[project.tickets]` in `pipeline.toml`) to get the task description.
```

- [ ] **Step 7: Verify no Traken-specific strings remain in any of the 5 files**

```bash
grep -nE "Traken|traken|PT-[0-9]+|teracloud" \
  ~/code/claude-plugins/agent-sdlc-pipeline/skills/{project-conventions,run-project,task-checklist,handoff,reflection}/SKILL.md
```
Expected: no output.

- [ ] **Step 8: Verify frontmatter `name:` fields match directory names**

```bash
for s in project-conventions run-project task-checklist handoff reflection; do
  grep -m1 "^name:" ~/code/claude-plugins/agent-sdlc-pipeline/skills/$s/SKILL.md
done
```
Expected: `name: project-conventions`, `name: run-project`,
`name: task-checklist`, `name: handoff`, `name: reflection` — in that
order, each matching its directory.

- [ ] **Step 9: Commit**

```bash
cd ~/code/claude-plugins
git add agent-sdlc-pipeline/skills/project-conventions agent-sdlc-pipeline/skills/run-project agent-sdlc-pipeline/skills/task-checklist agent-sdlc-pipeline/skills/handoff agent-sdlc-pipeline/skills/reflection
git commit -m "genericize and rename project-coupled skills; fix handoff/reflection"
```

---

### Task 8: Cross-file consistency check and plugin README

**Files:**
- Create: `agent-sdlc-pipeline/README.md`

**Interfaces:**
- Consumes: every skill/agent name and config key established in Tasks
  2-7 — this task only documents them, it does not introduce new ones.

- [ ] **Step 1: Verify every renamed skill is referenced by its new name everywhere**

```bash
cd ~/code/claude-plugins/agent-sdlc-pipeline
grep -rn "developing-traken\|run-traken\|traken-task-checklist" agents/ skills/
```
Expected: no output (if anything prints, an agent file still references
the old skill name — fix it before continuing).

- [ ] **Step 2: Full repo-wide Traken grep — the final check**

```bash
grep -rnE "Traken|traken|PT-[0-9]+|teracloud" \
  ~/code/claude-plugins/agent-sdlc-pipeline/agents \
  ~/code/claude-plugins/agent-sdlc-pipeline/skills
```
Expected: no output. (Deliberately excludes `agent-pipeline/` and
`pipeline.example.toml`, which are allowed to mention Traken only insofar
as `agent-pipeline/README.md` or similar might use it as an illustrative
example — re-check Task 2's diff-against-source confirmed those files are
untouched from an already-generic original, so this is not expected to
find anything there either, but is out of scope to fix in this task if it
does.)

- [ ] **Step 3: Write the plugin README**

`agent-sdlc-pipeline/README.md`:

```markdown
# agent-sdlc-pipeline

A multi-agent SDLC pipeline for Claude Code: ticket -> spec -> code ->
review -> test -> PR, plus a live read-only dashboard
(`agent-pipeline/`) showing what each agent is doing in real time.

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
Traken's own values.

## Use

```
@orchestrator <feature description or ticket ID>
```

or drive it step by step with `@product-owner`, `@developer`, etc.

`pipeline web` starts the live dashboard (see `agent-pipeline/README.md`
for the full toolkit CLI).
```

- [ ] **Step 4: Commit**

```bash
cd ~/code/claude-plugins
git add agent-sdlc-pipeline/README.md
git commit -m "add plugin README with per-project pipeline.toml setup"
```

---

### Task 9: Smoke-test install into a scratch project

**Files:** none created in this repo — this task verifies the plugin
against a throwaway project directory outside both repos.

- [ ] **Step 1: Create a scratch project and add the marketplace**

```bash
mkdir -p /tmp/plugin-smoke-test
cd /tmp/plugin-smoke-test
git init -q
claude plugin marketplace add ~/code/claude-plugins
claude plugin install agent-sdlc-pipeline
```

- [ ] **Step 2: Confirm the plugin's agents and skills are visible**

Start a Claude Code session in `/tmp/plugin-smoke-test` and check that
`@orchestrator`, `@product-owner`, etc. and skills like `grilling` and
`task-checklist` are available (they should appear the same way Traken's
own `.claude/agents` do today).

- [ ] **Step 3: Add a minimal `pipeline.toml` and confirm config-read behavior**

```bash
cp ~/.claude/plugins/*/agent-sdlc-pipeline/pipeline.example.toml /tmp/plugin-smoke-test/pipeline.toml
```

(Path may vary by how Claude Code lays out installed plugins — if the
above glob doesn't resolve, use `claude plugin list` or inspect
`~/.claude/plugins/` to find the installed copy of
`pipeline.example.toml`.)

Fill in `[project]` with `name = "SmokeTest"`, `task_pattern = "ISSUE-\\d+"`,
and leave `[project.tickets]`, `[project.stack]`, `[project.design]`,
`[project.checklist]` all blank (the intentional "nothing configured" case).

- [ ] **Step 4: Drive `@product-owner` with a fake feature request**

In the smoke-test session:

```
@product-owner Add a "mark as favorite" button to list items.
```

Expected: product-owner invokes `grilling` before writing anything (per
its existing, unmodified gate at the line matching "Do NOT proceed to
stories until grilling is complete") — confirm by observing it asks
clarifying questions rather than immediately producing a spec. This is
the specific "grill before implementation starts" behavior from the
spec's non-goals section — verify it survived the port unmodified, since
no task in this plan touched `product-owner.md`'s grilling gate itself.

- [ ] **Step 5: Confirm it asks for missing config rather than assuming Traken**

Continue the same session far enough to reach a point where the agent
would normally need `[project.tickets]` or `[project.stack]` (e.g. if
grilling reaches a question about how to verify the change, or if you
manually invoke `@developer` next). Confirm it asks you for the relevant
fact (ticket API, stack, run command) instead of defaulting to
`https://traken.ai` or `FastAPI + Jinja2 + htmx` anywhere.

- [ ] **Step 6: Report the result and clean up**

If both checks pass, the port is verified. Remove the scratch project:

```bash
rm -rf /tmp/plugin-smoke-test
```

If either check fails, do not clean up yet — note which file and which
line is still Traken-coupled or still skipping the grill gate, fix it in
the plugin repo, recommit, and re-run this task from Step 1.

---

## Self-Review Notes

- **Spec coverage:** Every table row in the spec's genericization table
  (§3) has a corresponding task/step above: orchestrator (Task 4),
  product-owner/developer/uxdesigner (Task 5), architect-reviewer/
  manual-tester/automation-tester (Task 6), the three renamed skills plus
  handoff/reflection (Task 7), the 7 confirmed-unchanged skills plus the
  toolkit (Task 2), the config schema (Task 3), repo/manifest scaffolding
  (Task 1), README + cross-check (Task 8), and the spec's own
  "verification / manual smoke test" section (Task 9).
- **Placeholder scan:** No TODO/TBD left; every find/replace block quotes
  real text pulled from the actual files during research, not paraphrased
  summaries. Task 7 Steps 3-5 are necessarily less line-exact than other
  tasks (the three files were confirmed coupled but not individually
  transcribed line-by-line during spec research, unlike the 7 agent
  files) — flagged explicitly in Task 7 Step 2 as a required read-before-edit
  step, not silently assumed.
- **Type/name consistency:** `run-project`, `project-conventions`,
  `task-checklist` are spelled identically across Tasks 4, 5, 6 (which
  reference them before they're created) and Task 7 (which creates them)
  — checked by re-reading each reference against Task 7's directory names.
  Config keys (`[project.tickets].api_base`/`token_file`/`auth_header`,
  `[project.stack].backend`/`frontend`/`test_command`/`run_command`,
  `[project.design].url`, `[project.checklist].dod_items`) are introduced
  once in Task 3 and referenced identically in every later task.
