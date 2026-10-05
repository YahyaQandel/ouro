"""Summarise everything known about a task, for a fresh session to read.

A long session eventually has to be abandoned. Starting a new one and saying
"continue on ABC-123" only works if the new session can find out what already
happened without replaying a 700 KB transcript.

Almost all of that summary already exists and needs no re-derivation: each
agent's *report back* is a summary its author wrote at the end of its own
work. Collecting those, in order, alongside the step states and the files
actually edited, is the handoff.
"""

from __future__ import annotations

import json
from pathlib import Path

from . import runs as runs_mod, tasks as tasks_mod, transcripts

REPORT_CHARS = 1400


def _dur(secs: float) -> str:
    if not secs or secs < 0:
        return "—"
    h, m = int(secs // 3600), int((secs % 3600) // 60)
    if h:
        return f"{h}h {m}m"
    return f"{m}m" if m else f"{int(secs)}s"


def _branch(task: tasks_mod.Task) -> str:
    for sd in task.sessions:
        for f in sorted(sd.glob("agent-*.jsonl")):
            try:
                rec = json.loads(open(f, errors="replace").readline())
            except (OSError, json.JSONDecodeError):
                continue
            if rec.get("gitBranch"):
                return rec["gitBranch"]
    return "—"


def _files_touched(agents: list[transcripts.Agent]) -> list[tuple[str, int]]:
    """Files an agent actually wrote to, by edit count."""
    counts: dict[str, int] = {}
    for a in agents:
        for t in a.tools:
            if t.kind != "edit":
                continue
            try:
                path = json.loads(t.detail).get("file_path")
            except (json.JSONDecodeError, AttributeError):
                path = None
            if path:
                counts[path] = counts.get(path, 0) + 1
    return sorted(counts.items(), key=lambda kv: -kv[1])


def _trim(text: str, limit: int = REPORT_CHARS) -> str:
    text = (text or "").strip()
    if len(text) <= limit:
        return text or "_(no report — still running or interrupted)_"
    cut = text[:limit]
    nl = cut.rfind("\n")
    return (cut[:nl] if nl > limit * 0.5 else cut).rstrip() + "\n\n_(report truncated)_"


def brief(cfg, task: tasks_mod.Task) -> str:
    agents = tasks_mod.agents_of(task)
    live = [a for a in agents if a.live]
    spans = [a for a in agents if a.start_ts]
    elapsed = (max(a.end_ts for a in spans) - min(a.start_ts for a in spans)) \
        if spans else 0

    L: list[str] = []
    L.append(f"# Resume brief — {task.key}")
    L.append("")
    L.append(f"- **Run directory**: `{task.run}`" if task.run
             else "- **Run directory**: none found")
    L.append(f"- **Branch**: `{_branch(task)}`")
    L.append(f"- **Sessions**: {len(task.sessions)} "
             f"({', '.join(s.parent.name[:8] for s in task.sessions) or '—'})")
    L.append(f"- **Agents**: {len(agents)} over {_dur(elapsed)}")
    L.append(f"- **State**: {'running — ' + ', '.join(a.role for a in live) if live else 'idle, nothing running'}")
    L.append("")

    # ── steps ────────────────────────────────────────────────
    if task.run:
        L.append("## Steps")
        L.append("")
        L.append("| Step | Artifact | State |")
        L.append("|---|---|---|")
        for st in runs_mod.steps(cfg, task.run):
            L.append(f"| {st['name']} | `{st['artifact'] or '—'}` | "
                     f"{'done' if st['done'] else 'not started'} |")
        L.append("")

    # ── what each agent concluded ────────────────────────────
    reported = [a for a in agents if a.report.strip()]
    if reported:
        L.append("## What each agent concluded")
        L.append("")
        L.append("_These are the agents' own reports, in order. They are the "
                 "summary — nothing here was re-derived._")
        L.append("")
        # Helpers an agent spawned for one mechanical edit each would bury
        # the pipeline's own reports; they get a line, not a section.
        for a in [x for x in reported if x.depth <= 1]:
            state = "running" if a.live else _dur(a.end_ts - a.start_ts)
            L.append(f"### {a.role} — {state}")
            L.append("")
            L.append(_trim(a.report))
            L.append("")
        helpers = [x for x in reported if x.depth > 1]
        if helpers:
            L.append("### Helper agents")
            L.append("")
            for a in helpers:
                first = next((l.strip() for l in a.report.splitlines() if l.strip()), "")
                L.append(f"- **{a.role[:44]}** ({_dur(a.end_ts - a.start_ts)}) — {first[:150]}")
            L.append("")

    # ── files ────────────────────────────────────────────────
    touched = _files_touched(agents)
    if touched:
        L.append("## Files edited")
        L.append("")
        for path, n in touched[:40]:
            try:
                rel = Path(path).relative_to(cfg.root)
            except ValueError:
                rel = Path(path)
            L.append(f"- `{rel}` ({n} edit{'s' if n > 1 else ''})")
        if len(touched) > 40:
            L.append(f"- _…and {len(touched) - 40} more_")
        L.append("")

    # ── in flight ────────────────────────────────────────────
    if live:
        L.append("## In flight")
        L.append("")
        for a in live:
            last = a.tools[-1] if a.tools else None
            L.append(f"- **{a.role}** since {a.start}"
                     + (f" — last: {last.kind} `{last.summary[:90]}`" if last else ""))
        L.append("")

    # ── artifacts ────────────────────────────────────────────
    if task.run:
        arts = runs_mod.artifacts(cfg, task.run)
        if arts:
            L.append("## Artifacts on disk")
            L.append("")
            for a in arts:
                L.append(f"- `{task.run / a['name']}` — {a['lines']} lines, "
                         f"last written {a['modified']}")
            L.append("")

    L.append("## To continue")
    L.append("")
    nxt = next((s for s in runs_mod.steps(cfg, task.run)
                if not s["done"]), None) if task.run else None
    if live:
        L.append(f"Work is still in flight ({', '.join(a.role for a in live)}). "
                 f"Check whether that session is still running before starting anything.")
    elif nxt:
        L.append(f"Next unfinished step is **{nxt['name']}** "
                 f"(no `{nxt['artifact']}` on disk yet).")
    else:
        L.append("Every configured step has produced its artifact.")
    L.append("")
    L.append(f"Read the artifacts above before acting — the spec and the "
             f"reports carry decisions and constraints that are not in the code.")
    return "\n".join(L)
