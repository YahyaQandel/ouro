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

import functools
import os
import subprocess
from pathlib import Path

from .config import project_slug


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


@functools.lru_cache(maxsize=None)
def repo_paths(root: Path) -> tuple[Path, Path] | None:
    """(toplevel, main checkout) of the git repo `root` is in; None outside git.

    Cached per root: one `git` call per process. Tests that build repos must
    call `repo_paths.cache_clear()`.
    """
    try:
        out = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--path-format=absolute",
             "--show-toplevel", "--git-common-dir"],
            capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return None
    lines = out.stdout.strip().splitlines()
    if out.returncode != 0 or len(lines) != 2:
        return None
    return Path(lines[0]), Path(lines[1]).parent


def main_worktree(root: Path) -> Path | None:
    """The main checkout of the git repo `root` is in; None outside git."""
    paths = repo_paths(root)
    return paths[1] if paths else None


def slugs(cfg) -> list[str]:
    """This project's slug, then the main checkout's when run from a worktree.

    Sessions started in the main checkout are stored under its slug, so a
    worktree of the same repo must look there too. A project in a repo
    subfolder maps to the same subfolder of the main checkout.
    """
    out = [cfg.slug]
    paths = repo_paths(cfg.root)
    if paths is None:
        return out
    toplevel, main = paths
    try:
        rel = cfg.root.resolve().relative_to(toplevel.resolve())
    except ValueError:
        return out
    twin = project_slug(main / rel)
    if twin not in out:
        out.append(twin)
    return out


def project_dirs(cfg) -> list[Path]:
    """Every `projects/<slug>` dir for this project across config dirs."""
    names = slugs(cfg)
    return [d / "projects" / s for d in config_dirs(cfg) for s in names
            if (d / "projects" / s).is_dir()]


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


def searched_line(dirs) -> str:
    """The "Searched: ..." line appended to every not-found message."""
    return f"Searched: {', '.join(str(d) for d in dirs) or 'nothing'}"
