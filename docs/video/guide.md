# Ouro, explained: video guide

Runtime 17:49. Each chapter below lists its timestamp, the files to open, and the full narration.

## Chapters

- `0:00` Ouro
- `0:14` The big picture
- `2:22` What's in the repo
- `3:25` Install & configure
- `4:16` Starting a run
- `5:08` Light vs Full
- `5:32` The agent cast
- `6:21` Spec: product owner & UX
- `7:37` Design gate: architect
- `8:11` Domain model (optional)
- `8:31` Build: developer
- `9:37` Parallel review
- `10:59` Triage & fix loop
- `11:38` E2E automation
- `11:58` Verify & Definition of Done
- `12:19` Pull request & fresh review
- `12:58` Reflection & memory
- `13:42` Run artifacts & logs
- `14:08` Run economy
- `14:26` The ouro CLI
- `15:04` Live dashboard
- `15:29` Skills library
- `15:42` Guardrails
- `15:59` One ticket, end to end
- `16:41` Why it matters
- `17:16` Map of the code

## Ouro

### `0:00` Title
This is Ouro. Ship tickets, not prompts. We start with the big picture, then walk through every step, agent and file. The bar at the bottom of each slide shows where to look in the repository.

## The big picture

### `0:14` The problem
Coding agents are very capable. What usually goes missing is process. With prompts, quality depends on you remembering to ask for tests, an architecture check, dark mode and the ticket update. Ouro flips that. You hand it a ticket, a pipeline of specialist agents runs every step a disciplined team would run, each behind a gate, and you get back a reviewed, tested pull request.

### `0:42` What Ouro is
Files: `README.md`, `ouro/.claude-plugin/plugin.json`

Ouro installs as a Claude Code plugin, version zero point five. The input is a ticket ID or a feature description. The output is a pull request that has already been reviewed and tested. In between, eight specialist agents cover spec, UX, architecture, optional domain modeling, test-driven development, manual testing and Playwright automation. Every stage has a gate.

### `1:10` The flow at a glance
Files: `ouro/agents/orchestrator.md`

Here is the whole pipeline: fourteen steps, numbered exactly as in the orchestrator file. First, understand the work: memory, the product owner, the UX designer, and a spec a human approves. Then design and build: an architect design gate, an optional domain model, and test-first development. Then prove and ship: parallel review, a capped fix loop, end-to-end tests, verification, the pull request, a fresh review, and reflection.

### `1:43` Four promises
Files: `README.md`

The README makes four promises. Ticket to pull request, hands-off. Quality gates built in. It fits your stack, through one file per project, pipeline.toml. And you can watch it live, on a read-only dashboard.

### `2:00` Ouro builds Ouro
Files: `pipeline.toml`, `memory/episodes/GH-25-developer-turn-budget-2026-11-28.yaml`

Ouro is built with Ouro. The repository has its own pipeline.toml. Issue G H twenty-five was delivered through Ouro itself, and its reflection is committed with real numbers: one hundred and sixty-one turns, eight bugs found and fixed, and a ninety-eight percent test pass rate.

## What's in the repo

### `2:22` Repository map
Files: `.claude-plugin/marketplace.json`, `ouro/`

In the repository, the ouro folder is the plugin itself, with plugin dot json holding the name and version. Inside it: eight agents, thirteen skills, and agent-pipeline, the toolkit with the command-line tool and the dashboard. pipeline dot example dot toml is the config template. So there are two layers: agents and skills in plain Markdown, and a Python toolkit that reads what Claude Code already records.

### `2:52` Agents folder
Files: `ouro/agents/*.md`

Each agent file has a header with its name, description, the exact tools it may use, and its default model. Most default to Sonnet; the automation tester uses the cheaper Haiku.

### `3:06` Toolkit folder
Files: `ouro/agent-pipeline/bin/`, `ouro/agent-pipeline/lib/agentpipeline/`, `ouro/agent-pipeline/web/`

The toolkit is one Python package with nine modules: the command line, config, transcripts, runs, tasks, usage, resume and the web server. It needs Python three point eleven, standard library only, with seventy-four tests and no build step.

## Install & configure

### `3:25` Install
Files: `README.md § Install`, `ouro/agent-pipeline/README.md`

To install, add this repository as a plugin marketplace and install ouro. Then copy pipeline dot example dot toml into your project as pipeline.toml and fill it in.

### `3:39` pipeline.toml — project & tickets
Files: `ouro/pipeline.example.toml`, `ouro/agent-pipeline/lib/agentpipeline/config.py`

pipeline.toml is the only place for project-specific facts. The project section sets the run folder and the ticket-key pattern that links tickets, runs and sessions. Budgets set the developer's turn budget. Tickets point at your ticket system's REST API, called with plain curl.

### `3:59` pipeline.toml — stack, models, design, DoD
Files: `ouro/pipeline.example.toml`

The stack section lists your test and run commands. Models pick Haiku, Sonnet or Opus per agent. Design points at your design system, and checklist holds your Definition of Done. Anything left blank, the agent asks you once.

## Starting a run

### `4:16` Kick-off
Files: `README.md § Use`, `ouro/agents/orchestrator.md`

A run starts with one mention in Claude Code: at orchestrator, plus a ticket ID. The orchestrator is the only agent that can dispatch others. Workers just report back, so nothing bypasses the gates.

### `4:31` Step 0 — Initialize
Files: `ouro/agents/orchestrator.md § Step 0`

Step zero, initialize. The orchestrator fetches the ticket with curl. It creates a separate git worktree and a branch named after the issue. It moves the ticket to In Progress and creates the run folder under dot scratch. It retrieves memory from past runs into a short brief. It writes a context digest of your project documents, so later agents read sixty lines instead of every doc. And it asks you two questions: Light or Full mode, and whether to run the domain modeler.

## Light vs Full

### `5:08` Light vs Full
Files: `ouro/agents/orchestrator.md § Light mode`

Light mode is for small changes: about three files or fewer, no new screen, no schema change. The orchestrator writes the spec, the developer builds, and one reviewer checks. Full mode runs every agent. The orchestrator recommends a mode, and picks Full when unsure. You choose on every ticket, and skipped steps are always marked as skipped.

## The agent cast

### `5:32` The cast
Files: `ouro/agents/`

Meet the cast. The orchestrator conducts and enforces every gate. The product owner writes stories and acceptance criteria. The UX designer proposes real design options. The architect designs before code and checks conformance after. The optional domain modeler shapes the business language. The developer works test-first on a turn budget. The manual tester tries to break the feature, and the automation tester writes the Playwright suite.

### `6:05` Least privilege
Files: `ouro/agents/*.md (frontmatter: tools:)`

Each agent has a least-privilege tool list. Only the orchestrator can launch agents, and the planners are read-only. Explicit tool lists also keep other tool definitions out of every agent's context, which saves cost.

## Spec: product owner & UX

### `6:21` Step 1a — Draft brief
Files: `ouro/agents/product-owner.md`, `ouro/agents/orchestrator.md § Step 1a`

Step one a. The product owner writes a user-facing brief: the problem, personas, draft stories, and every screen that needs a design decision. No code details.

### `6:34` Grilling & RICE
Files: `ouro/agents/product-owner.md § Workflows`, `ouro/skills/grilling/SKILL.md`

It gets there by grilling: a structured interview, at most five questions a round, each with a recommended answer. Facts it looks up in code; decisions it asks you. It also scores return on investment with RICE: reach, impact, confidence and effort.

### `6:53` Step 1b — UX designer
Files: `ouro/agents/uxdesigner.md`, `ouro/agents/orchestrator.md § Step 1b`

Step one b. The UX designer gets only the brief, and works inside your real design system in Claude Design. It produces two or three meaningfully different options per screen, with trade-offs, and never picks a favourite.

### `7:09` Step 1c — Spec
Files: `ouro/agents/product-owner.md § Specification Output`, `ouro/agents/orchestrator.md § Step 1c`

Step one c. The product owner picks an option per screen and writes the full spec. Every story has a persona, passes INVEST, and carries given, when, then acceptance criteria, plus the ROI table and what is out of scope.

### `7:26` Definition of Done & approval
Files: `ouro/agents/product-owner.md`, `ouro/agents/orchestrator.md § Step 1c`

The spec ends with a ten-item Definition of Done. Then comes the first human checkpoint: you approve the spec before any code is written.

## Design gate: architect

### `7:37` Step 2 — Design gate
Files: `ouro/agents/architect-reviewer.md § DESIGN mode`, `ouro/agents/orchestrator.md § Step 2`

Step two, the design gate. The architect designs before any code exists. It decides which modules change, the data flow, and the existing patterns to copy. It lists rejected alternatives, risks, and a file map, so later agents search once, not every time.

### `7:57` design.md & verdict
Files: `.scratch/<slug>/design.md`, `agent-logs/02-architect-design.md`

The output is design dot md. Design approved lets the developer start; spec insufficient goes back to the product owner, under the same two-round cap. From here, the design is binding.

## Domain model (optional)

### `8:11` Step 2b — Domain model
Files: `ouro/agents/ddd-modeler.md § MODEL mode`, `ouro/skills/domain-driven-design/`

Step two b is optional. The domain modeler writes the ubiquitous language, bounded contexts, aggregates with their invariants, and behaviour as domain verbs. It maps every acceptance criterion to a domain behaviour. The developer treats this model as binding too.

## Build: developer

### `8:31` Step 3 — Developer
Files: `ouro/agents/developer.md`, `ouro/agents/orchestrator.md § Step 3`

Step three, the developer. It reads your stack from pipeline.toml and never assumes a framework. It starts from the architect's file map, and works in strict red-green cycles: a failing test first, then the minimum code to pass it.

### `8:48` TDD rules
Files: `ouro/agents/developer.md § Core Principles`, `ouro/skills/tdd/SKILL.md`

Tests sit at public seams, work is sliced vertically, and expected values come from an independent source. A test that recomputes the code's answer is rejected.

### `9:00` Turn budget & PARTIAL
Files: `ouro/agents/developer.md § Turn Budget and PARTIAL`, `ouro/agent-pipeline/lib/agentpipeline/config.py`

Long work is handled with a turn budget, thirty-five by default. At eighty percent, the developer stops at the next green checkpoint, writes dev-progress dot md, and reports PARTIAL. A fresh developer continues from that file, up to four times. If two parts report the same next step, the run halts and asks you.

### `9:24` dev-report.md
Files: `.scratch/<slug>/dev-report.md`, `.scratch/<slug>/screenshots/`

Its gate is dev-report dot md: every criterion implemented and tested, light and dark screenshots, a file map, and an explicit list of deviations from the design.

## Parallel review

### `9:37` Step 4 — Parallel review
Files: `ouro/agents/orchestrator.md § Step 4`

Step four, parallel review. The architect checks conformance, the manual tester tries to break it, and, if enabled, the domain modeler checks alignment, all at once. Each gets paths, not pasted content, and none reruns the full suite.

### `9:55` 4a — Architect conformance
Files: `ouro/agents/architect-reviewer.md § CONFORMANCE mode`, `ouro/skills/code-review/SKILL.md`

The architect reviews on two separate axes: standards, meaning SOLID, conventions and code smells; and spec, meaning does the code do exactly what the spec says.

### `10:08` 4a — Evidence rules
Files: `ouro/agents/architect-reviewer.md`

It runs every acceptance-criterion test itself. A criterion without a passing test is a blocker. Findings are scoped to the diff, and the verdict is approved, approved with notes, or changes requested.

### `10:23` 4b — Manual tester
Files: `ouro/agents/manual-tester.md`

The manual tester's mission is to break it. For every criterion it designs happy, unhappy, edge and corner cases, then runs them against the real app.

### `10:35` 4b — Evidence or nothing
Files: `ouro/agents/manual-tester.md`

Its hard rule: evidence or nothing. A screenshot, a response or a failing test. Anything only read in code is labelled suspected. Screenshots always come from this worktree's own running code.

### `10:50` 4b — Filing bugs
Files: `ouro/agents/manual-tester.md § Bug filing`, `.scratch/<slug>/test-report.md`

Failures are filed as bugs in your ticket system, then reported to the orchestrator. The tester never launches the developer itself.

## Triage & fix loop

### `10:59` Step 4.4 — Triage
Files: `ouro/agents/orchestrator.md § Step 4.4`

Step four point four, triage, is never skipped. Agent findings are input, not conclusions. The orchestrator reproduces each finding, scopes it to the diff, and checks whether it already existed on the base branch. A blocker must be reproduced, in the diff, and a regression.

### `11:19` Step 4.5 — Fix loop
Files: `ouro/agents/orchestrator.md § Step 4.5`

Step four point five, the fix loop. Surviving findings go to the developer as one combined list, and it follows the diagnosing-bugs procedure. Only reviewers that reported issues re-run. The hard limit is two iterations; after that, you decide.

## E2E automation

### `11:38` Step 5 — Automation tester
Files: `ouro/agents/automation-tester.md`, `ouro/agents/orchestrator.md § Step 5`

Step five, Full mode only. The automation tester turns the scenarios into a Playwright suite with page objects and test IDs. If a test fails, it fixes the test, never the app.

### `11:52` Three clean runs
Files: `ouro/agents/automation-tester.md`

The gate: all tests pass headless, three runs in a row, with no flakiness.

## Verify & Definition of Done

### `11:58` Step 6 — Final verification
Files: `ouro/agents/orchestrator.md § Step 6`

Step six runs every test suite in full, exactly once, with quiet output. Everything must pass.

### `12:06` task-checklist & DoD
Then the task-checklist skill enforces your Definition of Done: release notes, user docs and API reference. Work is finished when someone else can find out it happened.

## Pull request & fresh review

### `12:19` Step 7 — Pull request
Files: `ouro/agents/orchestrator.md § Step 7`

Step seven, the pull request. It carries screenshots, test results, and an agent approval checklist that never claims an approval that did not happen.

### `12:30` PR rules
Files: `ouro/agents/orchestrator.md § Commit Conventions`

Issue IDs go in every commit, there is no AI attribution, the ticket moves to In Review, and the orchestrator never merges. That stays human.

### `12:41` Step 7.5 — Fresh review
Files: `ouro/agents/orchestrator.md § Step 7.5`, `ouro/skills/code-review/SKILL.md`

Step seven point five. A fresh session reviews the pull request with only the diff, the spec and the design. The author never reviews its own work. It reports standards and spec separately: pass, pass with notes, or fail.

## Reflection & memory

### `12:58` Step 8 — Reflection
Files: `ouro/skills/reflection/SKILL.md`, `ouro/agents/orchestrator.md § Step 8`

Step eight, reflection, runs even on failed runs. It records real token cost and diff size, scores the run, and finds root causes.

### `13:09` The knowledge ladder
Files: `memory/episodes/`, `memory/observations/`, `memory/lessons/`, `memory/strategies/`, `memory/metrics.yaml`

Reflection writes to memory, where knowledge must earn trust. Every run writes an episode. An episode may propose an observation, and after three independent confirming runs it becomes a lesson. Contradictions are kept, unconfirmed lessons decay, and one run can never promote its own belief.

### `13:31` Memory at the next start
Files: `ouro/skills/memory-retrieval/SKILL.md`

At the next run's step zero, memory retrieval picks the most relevant episodes and lessons into a brief under forty lines. That closes the loop.

## Run artifacts & logs

### `13:42` The run folder
Files: `.scratch/<feature-slug>/`, `ouro/agents/orchestrator.md § Handoff artifacts`

Every run lives in its own folder under dot scratch. Every handoff between agents is a file: the brief, spec, design, reports, screenshots, logs and bugs. Agents pass paths, never content.

### `13:58` pipeline-status.md
Files: `ouro/agents/orchestrator.md § Pipeline Status Tracking`

pipeline-status dot md is the run's heartbeat: a row per step with status, verdict and iteration, updated at every transition.

## Run economy

### `14:08` Ten rules
Files: `ouro/agents/orchestrator.md § Run Economy`, `README.md § Keeping runs cheap`

Most cost is context resent to many agents, not code. So the orchestrator follows ten economy rules: pass paths, read the least that proves a gate, quiet test output, right-sized models, the full suite once, and Light mode for small work.

## The ouro CLI

### `14:26` ouro --help
Files: `ouro/agent-pipeline/lib/agentpipeline/cli.py`, `ouro/agent-pipeline/README.md`

The ouro command-line tool has nine subcommands. Its key idea: nothing needs to write logs, because Claude Code already records every sub-agent.

### `14:37` ouro agents & tasks
Files: `ouro/agent-pipeline/lib/agentpipeline/cli.py`

Ouro agents shows the agent tree for a ticket. Ouro tasks lists every ticket with its runs and sessions.

### `14:46` ouro usage
Files: `ouro/agent-pipeline/lib/agentpipeline/usage.py`

Ouro usage reports tokens per agent with a weighted cost figure, and it never exposes transcript text.

### `14:54` ouro resume
Files: `ouro/agent-pipeline/lib/agentpipeline/resume.py`

Ouro resume writes a brief for continuing in a fresh session: what each agent concluded, what changed, and the next step.

## Live dashboard

### `15:04` ouro web
Files: `ouro/agent-pipeline/lib/agentpipeline/web.py`, `ouro/agent-pipeline/web/`

Ouro web opens the read-only live dashboard on localhost: the step spine, the agent tree and the artifacts.

### `15:12` Inside one agent
Files: `ouro/agent-pipeline/web/app.js`

Click an agent to see its dispatch prompt, its report, and its tool-by-tool activity, where you can watch the red-green loop happen.

### `15:22` Artifacts & live updates
Files: `ouro/agent-pipeline/lib/agentpipeline/web.py`

Updates stream every two seconds. Keep it on localhost, because it serves raw transcripts.

## Skills library

### `15:29` Skills: craft
Files: `ouro/skills/`

Thirteen skills back the agents: grilling, test-driven development, diagnosing bugs, memory, reflection and more. Handoff, to-spec and to-tickets you can call yourself.

## Guardrails

### `15:42` Human checkpoints & hard stops
Files: `ouro/agents/orchestrator.md § Rules`, `§ Error Handling`, `§ Step Completion Guardrails`

The human checkpoints: the mode, the domain modeler, the spec, missing config, what to do after a halt, and the merge. And the hard stops: a gate failed twice, a third fix round, no progress, or a Light ticket that grew too big.

## One ticket, end to end

### `15:59` SHOP-142, part 1
One example ticket, SHOP-142: save catalogue filters. The orchestrator sets up, you choose Full, the product owner and designer produce a spec with six acceptance criteria, and you approve.

### `16:14` SHOP-142, part 2
The architect designs it, with cookie storage rejected. The developer builds it test-first. The tester reproduces one real bug with a screenshot; triage drops two weaker findings; one fix round passes.

### `16:30` SHOP-142, part 3
Playwright passes three times, every suite runs once, the pull request opens, a fresh session reviews it, reflection updates memory, and you merge.

## Why it matters

### `16:41` For business
Why it matters. For business: predictable delivery, evidence instead of claims, visible cost, your existing tools, and a process that improves with every run.

### `16:53` For CTOs & VPs
For CTOs and VPs: governance by construction. Humans own the key decisions, architecture is checked twice, findings are verified, and every loop is bounded.

### `17:06` For developers
For developers: everything is readable Markdown and plain files, real test-driven development, and one config file per project.

## Map of the code

### `17:16` Where to look: prompts
After the video: the whole flow is in the orchestrator file under ouro slash agents. Each agent has its own file, and each skill lives at ouro slash skills.

### `17:28` Where to look: toolkit & config
Config is pipeline dot example dot toml and config dot py. The toolkit is under agent-pipeline, and run memory is in the memory folder.

### `17:39` Close
One conductor, seven specialists, fourteen gated steps, and a memory that learns. Ship tickets, not prompts.
