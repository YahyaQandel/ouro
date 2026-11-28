"""Group everything about one piece of work under its task key.

A run leaves traces in two unrelated places -- a `.scratch/<slug>/` artifact
directory and one or more Claude session transcripts -- and nothing on disk
links them. Resolving each by "most recently touched" independently is what
lets the dashboard show one task's agents beside another task's artifacts.

The task key is the join. It is recovered from whichever source has it, in
descending order of reliability:

  1. the run directory name          (`abc-123-add-widget` -> ABC-123)
  2. any agent's dispatch prompt     ("Run the full agent pipeline on ABC-123")
  3. any user message in the session

Source 3 matters less than it looks: a session often opens with prose that
names no ticket at all (a real one here began "there is not ticket for that
bug"), and the key only enters when the orchestrator is dispatched. So a
session is keyed by scanning its agents, not its opening message.
"""

from __future__ import annotations

import dataclasses
import json
import re
from pathlib import Path

from . import locate, runs as runs_mod, transcripts

# Deliberately loose: projects use JIRA-ish keys, but nothing here assumes a
# particular prefix. Overridden per project with [project] task_pattern.
DEFAULT_TASK_PATTERN = r"[A-Z][A-Z0-9]{1,9}-\d+"


def pattern(cfg) -> re.Pattern:
    return re.compile(getattr(cfg, "task_pattern", None) or DEFAULT_TASK_PATTERN)


def _first_key(rx: re.Pattern, text: str) -> str | None:
    m = rx.search((text or "").upper())
    return m.group(0) if m else None


def key_of_run(rx: re.Pattern, run: Path) -> str | None:
    return _first_key(rx, run.name)


def key_of_session(rx: re.Pattern, session_dir: Path) -> str | None:
    """Scan the session's agent dispatches for a task key."""
    for f in sorted(session_dir.glob("agent-*.jsonl")):
        try:
            with open(f, errors="replace") as fh:
                head = fh.readline()
        except OSError:
            continue
        try:
            rec = json.loads(head)
        except json.JSONDecodeError:
            continue
        content = rec.get("message", {}).get("content", "")
        if isinstance(content, list):
            content = " ".join(b.get("text", "") for b in content
                               if isinstance(b, dict))
        key = _first_key(rx, str(content)[:4000])
        if key:
            return key
    return None


@dataclasses.dataclass
class Task:
    key: str
    run: Path | None
    sessions: list[Path]
    activity: float          # newest mtime across everything it owns

    @property
    def label(self) -> str:
        return self.run.name if self.run else self.key


def _activity(paths: list[Path]) -> float:
    best = 0.0
    for p in paths:
        files = list(p.rglob("*.md")) if p.is_dir() and not p.name == "subagents" \
            else list(p.glob("agent-*.jsonl"))
        for f in files:
            try:
                best = max(best, f.stat().st_mtime)
            except OSError:
                pass
    return best


def index(cfg) -> list[Task]:
    """Every task with a run directory or a session, most recent first."""
    rx = pattern(cfg)
    by_key: dict[str, dict] = {}

    for run in runs_mod.runs(cfg):
        key = key_of_run(rx, run)
        if not key:
            continue
        by_key.setdefault(key, {"run": None, "sessions": []})["run"] = run

    for sd in locate.session_dirs(cfg):
        key = key_of_session(rx, sd)
        if not key:
            continue
        by_key.setdefault(key, {"run": None, "sessions": []})["sessions"].append(sd)

    out = [
        Task(key=k, run=v["run"], sessions=v["sessions"],
             activity=_activity([p for p in [v["run"], *v["sessions"]] if p]))
        for k, v in by_key.items()
    ]
    out.sort(key=lambda t: t.activity, reverse=True)
    return out


def resolve(cfg, key: str | None) -> Task | None:
    """A task by key (case-insensitive), else the most recently active one."""
    all_tasks = index(cfg)
    if not all_tasks:
        return None
    if not key:
        return all_tasks[0]
    key = key.upper()
    return next((t for t in all_tasks if t.key == key), None)


def agents_of(task: Task) -> list[transcripts.Agent]:
    """Every agent across every session that worked this task."""
    out: list[transcripts.Agent] = []
    for sd in task.sessions:
        out.extend(transcripts.load_agents(sd))
    out.sort(key=lambda a: a.start_ts or 0)
    return out
