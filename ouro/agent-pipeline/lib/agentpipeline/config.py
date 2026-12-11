"""Per-project configuration for the agent-pipeline toolkit.

The toolkit itself is generic: it contains no project names, paths, agent
names, or step lists. Everything project-shaped comes from a `pipeline.toml`
that lives in the *project* being watched, found by walking up from the
working directory. A project with no `pipeline.toml` still works -- every
setting has a generic default.
"""

from __future__ import annotations

import dataclasses
import os
import tomllib
from pathlib import Path

CONFIG_NAME = "pipeline.toml"

# Artifacts a run may produce. Generic defaults; a project overrides
# [[steps]] in its pipeline.toml to match its own pipeline.
DEFAULT_STEPS = [
    {"name": "Spec", "artifact": "spec.md"},
    {"name": "Implementation", "artifact": "dev-report.md"},
    {"name": "Review", "artifact": "arch-review.md"},
    {"name": "Test", "artifact": "test-report.md"},
]


DEFAULT_DEVELOPER_TURNS = 35
DEFAULT_DEVELOPER_CONTINUATIONS = 4


class ConfigError(ValueError):
    """A pipeline.toml value is present but unusable."""


def _check_budget(key: str, value, minimum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ConfigError(f"[project.budgets] {key} must be an integer "
                          f">= {minimum}, got {value!r}")
    return value


def _int_setting(table: dict, key: str, default: int, minimum: int) -> int:
    return _check_budget(key, table.get(key, default), minimum)


@dataclasses.dataclass
class Config:
    root: Path                      # project root (dir holding pipeline.toml)
    name: str                       # display name
    run_dir: Path                   # where per-run artifacts are written
    status_file: str                # run-status file inside a run dir
    steps: list[dict]               # [{name, artifact}]
    search_dirs: list[Path]         # extra Claude config dirs to search
    ignore_dirs: list[str]          # run-dir subdirs to skip when listing artifacts
    memory_dir: Path                # cross-run agent memory, if the project keeps one
    task_pattern: str               # regex matching this project's issue keys
    port: int
    developer_turns: int = DEFAULT_DEVELOPER_TURNS
    developer_continuations: int = DEFAULT_DEVELOPER_CONTINUATIONS

    def __post_init__(self):
        # Also guards Config built directly, not only via load().
        _check_budget("developer_turns", self.developer_turns, 5)
        _check_budget("developer_continuations", self.developer_continuations, 0)

    def get(self, key: str) -> str:
        """Flat lookup for the shell scripts (`ouro config --get run_dir`)."""
        values = {
            "root": str(self.root), "name": self.name,
            "run_dir": str(self.run_dir), "status_file": self.status_file,
            "memory_dir": str(self.memory_dir), "port": str(self.port),
            "task_pattern": self.task_pattern,
            "slug": self.slug,
            "developer_turns": str(self.developer_turns),
            "developer_continuations": str(self.developer_continuations),
        }
        if key not in values:
            raise KeyError(f"unknown config key {key!r}; "
                           f"known: {', '.join(sorted(values))}")
        return values[key]

    @property
    def slug(self) -> str:
        """Claude Code's on-disk slug for this project's root."""
        return project_slug(self.root)


def project_slug(path: Path) -> str:
    """Claude Code's on-disk slug for a project path."""
    return str(path).replace("/", "-").replace(".", "-")


def find_config(start: Path | None = None) -> Path | None:
    """Nearest pipeline.toml walking up from `start` (default: cwd)."""
    cur = (start or Path.cwd()).resolve()
    for d in [cur, *cur.parents]:
        candidate = d / CONFIG_NAME
        if candidate.is_file():
            return candidate
    return None


def load(start: Path | None = None) -> Config:
    path = find_config(start)
    data: dict = {}
    if path:
        with open(path, "rb") as fh:
            data = tomllib.load(fh)
        root = path.parent
    else:
        # No config: treat the nearest git repo (or cwd) as the project.
        cur = (start or Path.cwd()).resolve()
        root = next((d for d in [cur, *cur.parents] if (d / ".git").exists()), cur)

    project = data.get("project", {})
    transcripts = data.get("transcripts", {})
    web = data.get("web", {})

    budgets = project.get("budgets", {})
    if not isinstance(budgets, dict):
        raise ConfigError(f"[project.budgets] must be a table, got {budgets!r}")
    developer_turns = _int_setting(
        budgets, "developer_turns", DEFAULT_DEVELOPER_TURNS, 5)
    developer_continuations = _int_setting(
        budgets, "developer_continuations", DEFAULT_DEVELOPER_CONTINUATIONS, 0)

    def expand(p: str) -> Path:
        return Path(os.path.expanduser(os.path.expandvars(p)))

    return Config(
        root=root,
        name=project.get("name") or root.name,
        run_dir=root / project.get("run_dir", ".scratch"),
        status_file=project.get("status_file", "pipeline-status.md"),
        steps=data.get("steps") or DEFAULT_STEPS,
        search_dirs=[expand(p) for p in transcripts.get("search", [])],
        ignore_dirs=project.get("ignore_dirs", ["screenshots"]),
        memory_dir=root / project.get("memory_dir", "memory"),
        task_pattern=project.get("task_pattern", ""),
        port=int(web.get("port", 7391)),
        developer_turns=developer_turns,
        developer_continuations=developer_continuations,
    )
