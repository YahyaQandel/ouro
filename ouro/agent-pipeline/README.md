# agent-pipeline

Live visibility into a Claude Code multi-agent pipeline: which agents are
running, what each was told to do, what it did, what it reported back, and
which artifacts exist.

**This directory is generic.** It contains no project names, paths, agent
names, or step lists. Drop it into any project. Everything project-shaped
lives in that project's `pipeline.toml`.

## Where the data comes from

Nothing needs to write logs. Claude Code already records every subagent:

```
<config-dir>/projects/<project-slug>/<session-id>/subagents/agent-<id>.jsonl
```

- **record 0** — the dispatch prompt its parent sent it
- **last assistant text** — its report back
- **everything between** — its tool-by-tool activity

Those three things *are* the agent-to-agent communication. Parentage is
recovered by matching a spawn tool call's `prompt` to a child's dispatch, so
an agent that spawns its own helpers shows up nested rather than flat.

`<config-dir>` is not one fixed place — it can be `$CLAUDE_CONFIG_DIR`,
`~/.claude`, or a project root that sets itself as one, and the same project
often has sessions in more than one. All are searched and merged.

## Install into a project

```bash
# once, from anywhere
ln -s /path/to/agent-pipeline/bin/ouro ~/bin/ouro

# per project
cp /path/to/agent-pipeline/pipeline.example.toml <project>/pipeline.toml
$EDITOR <project>/pipeline.toml
```

Config is resolved from your **working directory** (nearest `pipeline.toml`
walking up), not from where the toolkit lives — so one copy serves every
project. A project with no `pipeline.toml` still works on generic defaults.

## Use

```bash
pipeline                 # agents for the current task, nested as a tree
ouro tasks           # every task, with its run and sessions
ouro resume PT-185   # summarised brief for continuing a task
ouro save-run [SLUG] # from a worktree: copy run notes to the main checkout
ouro show <id|name>  # dispatch prompt + report for one agent
ouro show dev -t     # ...plus its full tool timeline
ouro follow          # stream the active agent's activity
ouro web             # live dashboard in a browser (--background: detached)
ouro usage           # token usage per agent for the task (table)
ouro usage --json    # same, machine-readable (--task KEY, --session ID)
ouro config          # resolved config (what the shell scripts read)
```

`--task PT-185` pins one task; without it, the most recently active one wins.
Give `--task` and `--session` before the subcommand (`pipeline --task PT-185
agents`); `ouro usage` also accepts them after it
(`ouro usage --json --task PT-185`). From a git worktree, sessions started
in the main checkout are found too.

### Token usage

`ouro usage` sums, per agent, the unique API messages in the subagent
transcripts (one message spans several transcript lines; each is counted once
by `message.id`). A task's usage covers every session joined to its key.
`--session` wins over `--task`. Columns: turns, context size per turn (first,
average, peak), tool output, output tokens, total tokens, and a weighted
figure:

    weighted = input*1 + cache read*0.1 + cache write*1.25 + output*5

in input-token equivalents. It is a relative cost figure, not billing; the
weights are in the `--json` output. Tool output is approximate (characters / 4).
A live agent's last line may be half-written and is skipped, so totals can lag
by the turn in flight. Output holds numbers and agent labels only, never
transcript text. Repeated roles are numbered (`developer`, `developer #2`).

Below the table, a **TOOL OUTPUT SHARE** block shows what kind of work the tool
output came from, per agent and for the whole run (`-` when an agent returned
no tool output). Each tool call is classified by name, and for `Bash` by the
first word of the command:

| Category | Tool calls |
|----------|------------|
| read | `Read`; `cat`, `head`, `tail`, `sed -n` |
| search | `Grep`, `Glob`; `grep`, `rg`, `find`, `ls` |
| command | other `Bash` (builds, test runs, git) |
| edit | `Edit`, `Write`, `MultiEdit`, `NotebookEdit` |
| other | everything else, including MCP tools and results with no matching call |

A share is that category's tool-result characters divided by all tool-result
characters, so it is a share of tool output, not of all tokens. `--json` adds a
`categories` object to every agent and to `totals`, each category holding
`tokens` (approximate, characters / 4), `calls` and `share` (0 to 1).
Only the tool name and the command's first word are inspected; no command or
output text is kept.

### Budgets

`[project.budgets]` in `pipeline.toml`: `developer_turns` (integer >= 5,
default 35) and `developer_continuations` (integer >= 0, default 4). A bad value
stops every command with a message naming the key. Read them with
`ouro config --get developer_turns`.

## The task key is the join

A run leaves traces in two unrelated places -- a `.scratch/<slug>/` artifact
directory and one or more session transcripts -- and nothing on disk links
them. Resolving each by "most recently touched" independently is what lets one
task's agents appear beside another task's artifacts.

The issue key (`task_pattern` in pipeline.toml) is the join. It is recovered
from the run directory name, then from any agent's dispatch prompt, then from
the session's messages -- in that order, because a session often opens with
prose naming no ticket at all, and the key only enters when the orchestrator
is dispatched.

So one task can span several sessions, and the dashboard's task picker
repoints agents, artifacts and steps together.

## Continuing a task in a new session

A long session eventually has to be abandoned. `ouro resume <KEY>` prints
a brief for the next one: run directory and branch, step states, **each
agent's own report back**, the files actually edited, what is still in flight,
and which step comes next. The reports are the summary -- they were written by
their authors at the end of their own work, so nothing is re-derived.

```bash
ouro resume PT-185            # print it
ouro resume PT-185 --write    # save to <run>/resume-brief.md
```

In the dashboard, the **Resume brief** button renders the same thing.

`ouro web` serves a read-only dashboard on loopback: step bar, agent tree
with live state, artifacts, and per-agent Dispatch / Activity / Report tabs.
It updates over SSE — no reload. You keep driving the pipeline from Claude
Code; this only watches.

The dashboard starts on its own when a ticket run starts. At Step 0 the
orchestrator runs `ouro --task <KEY> web --background`, which starts the
server detached, or reuses this project's dashboard if one already answers on
the port, and prints one line with a URL like
`http://127.0.0.1:7391/?task=GH-123`; `?task=` opens it with that ticket
selected. Each ticket runs in its own worktree (its own project root), so if
the port is in use by another ticket's dashboard or another program, it moves
up to the next free port, up to 9 above the configured one; the printed URL is
the one to open. Only if all ten are in use does it print a message and
return; the run carries on. Dashboards from before 0.6.0 have no `/api/ping`
and are never reused: stop them after upgrading. It always exits 0. Server output goes
to `<run_dir>/web.log`. To stop a detached dashboard, find it with
`lsof -i :7391` (or the port in the printed URL) and kill that PID.

## Layout

```
bin/ouro                         entrypoint (python3, stdlib only; bin/pipeline is an alias)
bin/pipeline-monitor.sh          terminal pane: run status + artifacts
bin/pipeline-watch.sh            terminal pane: artifact contents as written
bin/pipeline-dashboard.applescript   iTerm2 3-pane layout
lib/agentpipeline/config.py      loads pipeline.toml; all defaults generic
lib/agentpipeline/locate.py      finds Claude config dirs and sessions
lib/agentpipeline/transcripts.py parses subagent JSONL into an agent tree
lib/agentpipeline/runs.py        reads a run's artifacts and step state
lib/agentpipeline/tasks.py       joins runs + sessions under an issue key
lib/agentpipeline/resume.py      builds the cross-session handoff brief
lib/agentpipeline/web.py         stdlib HTTP + SSE server
lib/agentpipeline/cli.py         terminal front-end
web/                             dashboard front-end (no build step)
```

The shell scripts hold no project paths either — they read `ouro config
--get run_dir` / `--get memory_dir`, so `pipeline.toml` stays the single
source of truth.

## Requirements

Python 3.11+ (`tomllib`). No third-party packages, no build step, no install.
git 2.31+ for the worktree and locate features.

CI (`.github/workflows/tests.yml`) runs the unit tests on every pull request
to `main` and every push to `main`, on Python 3.11 (the minimum) and 3.14
(latest stable). Run the same command locally from the repo root:

```
python3 -m unittest discover -s ouro/agent-pipeline/tests -t ouro/agent-pipeline
```

git 2.31+ is needed to find a worktree's main checkout (`--path-format=absolute`).
With older git that lookup fails and only the worktree's own sessions are
found.

## Security

The dashboard binds to `127.0.0.1` only. It serves raw agent transcripts,
which contain whatever those agents read — treat it as you would the
transcripts themselves, and don't expose the port.
