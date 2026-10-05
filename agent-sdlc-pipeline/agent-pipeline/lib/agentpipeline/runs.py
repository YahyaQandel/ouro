"""Read a pipeline run's artifact directory.

A "run" is one directory under the configured `run_dir` (`.scratch/<slug>/`
by default) holding whatever markdown the pipeline writes -- a status file,
handoff artifacts, bug reports. Which artifacts matter is per-project and
comes from `[[steps]]` in pipeline.toml; this module never assumes a name.
"""

from __future__ import annotations

import time
from pathlib import Path


def runs(cfg) -> list[Path]:
    """Run directories, most recently touched first.

    A run is a directory that actually holds markdown; sibling scratch dirs
    (a shared `screenshots/`, say) are not runs and would otherwise sort to
    the top the moment anything touched them.
    """
    if not cfg.run_dir.is_dir():
        return []
    dirs = [d for d in cfg.run_dir.iterdir()
            if d.is_dir() and any(d.rglob("*.md"))]
    return sorted(dirs, key=lambda d: _touched(d), reverse=True)


def _touched(d: Path) -> float:
    times = [f.stat().st_mtime for f in d.rglob("*.md")]
    return max(times) if times else d.stat().st_mtime


def resolve(cfg, slug: str | None) -> Path | None:
    all_runs = runs(cfg)
    if slug:
        return next((r for r in all_runs if r.name == slug), None)
    return all_runs[0] if all_runs else None


def artifacts(cfg, run: Path) -> list[dict]:
    """Every markdown artifact in the run, with live/size metadata."""
    out = []
    now = time.time()
    for f in sorted(run.rglob("*.md")):
        rel = f.relative_to(run)
        if rel.parts and rel.parts[0] in cfg.ignore_dirs:
            continue
        st = f.stat()
        out.append({
            "name": str(rel),
            "lines": sum(1 for _ in open(f, errors="replace")),
            "bytes": st.st_size,
            "modified": time.strftime("%H:%M:%S", time.localtime(st.st_mtime)),
            "fresh": (now - st.st_mtime) < 90,
        })
    return sorted(out, key=lambda a: a["name"])


def steps(cfg, run: Path) -> list[dict]:
    """Configured steps, marked done when their artifact exists."""
    out = []
    for s in cfg.steps:
        artifact = s.get("artifact")
        path = run / artifact if artifact else None
        out.append({
            "name": s.get("name", artifact or "?"),
            "artifact": artifact,
            "done": bool(path and path.is_file()),
        })
    return out


def read_artifact(run: Path, name: str) -> str | None:
    """Artifact contents, refusing any path that escapes the run dir."""
    target = (run / name).resolve()
    if not str(target).startswith(str(run.resolve()) + "/") or not target.is_file():
        return None
    return open(target, errors="replace").read()
