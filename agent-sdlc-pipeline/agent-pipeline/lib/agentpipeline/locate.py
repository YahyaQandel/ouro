"""Find Claude Code's own transcripts for a project.

Claude Code writes a JSONL transcript per session, and one per subagent:

    <config-dir>/projects/<project-slug>/<session-id>.jsonl
    <config-dir>/projects/<project-slug>/<session-id>/subagents/agent-<id>.jsonl

There is no single config dir. It can be `$CLAUDE_CONFIG_DIR`, `~/.claude`,
or -- when a project sets it -- the project root itself, and the same project
routinely has sessions under more than one. So we search every candidate and
merge, rather than assuming a location. This is the whole reason the toolkit
needs no per-project wiring to find agent activity.
"""

from __future__ import annotations

import os
from pathlib import Path


def config_dirs(cfg) -> list[Path]:
    """Candidate Claude config dirs, most specific first, de-duplicated."""
    out: list[Path] = []
    env = os.environ.get("CLAUDE_CONFIG_DIR")
    if env:
        out.extend(Path(os.path.expanduser(p)) for p in env.split(":") if p)
    out.extend(cfg.search_dirs)
    out.append(cfg.root)              # project configured as its own config dir
    out.append(Path.home() / ".claude")
    seen, uniq = set(), []
    for d in out:
        d = d.expanduser()
        if d not in seen and (d / "projects").is_dir():
            seen.add(d)
            uniq.append(d)
    return uniq


def project_dirs(cfg) -> list[Path]:
    """Every `projects/<slug>` dir for this project across config dirs."""
    return [d / "projects" / cfg.slug for d in config_dirs(cfg)
            if (d / "projects" / cfg.slug).is_dir()]


def session_dirs(cfg) -> list[Path]:
    """Every session dir holding subagent transcripts, newest activity first."""
    found = []
    for pdir in project_dirs(cfg):
        for sub in pdir.glob("*/subagents"):
            files = list(sub.glob("agent-*.jsonl"))
            if files:
                found.append((max(f.stat().st_mtime for f in files), sub))
    found.sort(reverse=True)
    return [s for _, s in found]


def newest_session(cfg) -> Path | None:
    dirs = session_dirs(cfg)
    return dirs[0] if dirs else None


def resolve_session(cfg, session: str | None) -> Path | None:
    """Session dir by id prefix, or the most recently active one."""
    if not session:
        return newest_session(cfg)
    for s in session_dirs(cfg):
        if s.parent.name.startswith(session):
            return s
    return None
