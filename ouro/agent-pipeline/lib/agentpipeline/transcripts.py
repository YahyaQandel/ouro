"""Parse subagent transcripts into agents, their traffic, and their tree.

Record 0 of a subagent transcript is the *dispatch* -- the prompt its parent
sent it. The last assistant text is its *report back*. Everything between is
that agent's tool-by-tool activity. Those three things are the agent-to-agent
communication; no cooperation from the orchestrator prompt is required.

Parentage is recovered by matching an `Agent`/`Task` tool call's `prompt`
input against a child's dispatch text: the parent literally wrote the child's
first message, so the two are byte-identical at the head. That gives a real
tree (an agent that spawns its own helpers shows up nested) rather than the
flat list a terminal pane shows.
"""

from __future__ import annotations

import dataclasses
import datetime
import json
import re
import time
from pathlib import Path

SPAWN_TOOLS = {"Agent", "Task"}
LIVE_AFTER_SECONDS = 90

# What a tool call did, which is the question you actually scan the timeline
# for. Hue answers it before the text is read: `edit` and `run` change the
# repo, `read` and `search` do not.
TOOL_KINDS = {
    "Read": "read", "NotebookRead": "read",
    "Grep": "search", "Glob": "search", "WebSearch": "search",
    "WebFetch": "search", "ListMcpResourcesTool": "search",
    "Edit": "edit", "Write": "edit", "MultiEdit": "edit",
    "NotebookEdit": "edit",
    "Bash": "run", "BashOutput": "run", "KillShell": "run",
    "Agent": "spawn", "Task": "spawn",
}
RESULT_CHARS = 400


def _clock(ts: str) -> str:
    """Transcript timestamps are UTC; render in the operator's local zone."""
    try:
        return (datetime.datetime.fromisoformat(ts.replace("Z", "+00:00"))
                .astimezone().strftime("%H:%M:%S"))
    except (ValueError, AttributeError):
        return (ts or "")[11:19]


def _epoch(ts: str) -> float:
    try:
        return (datetime.datetime.fromisoformat(ts.replace("Z", "+00:00"))
                .timestamp())
    except (ValueError, AttributeError):
        return 0.0


def text(msg: dict) -> str:
    c = msg.get("content", "")
    if isinstance(c, str):
        return c
    return "\n".join(b.get("text", "") for b in (c or [])
                     if isinstance(b, dict) and b.get("type") == "text")


@dataclasses.dataclass
class ToolCall:
    time: str
    name: str
    kind: str
    summary: str
    detail: str
    result: str = ""


@dataclasses.dataclass
class Agent:
    id: str
    role: str
    path: str
    start: str
    end: str
    messages: int
    tools: list[ToolCall]
    dispatch: str
    report: str
    live: bool
    named: bool = False        # role came from an explicit "You are the X agent"
    start_ts: float = 0.0
    end_ts: float = 0.0
    parent: str | None = None
    depth: int = 0

    def as_row(self) -> dict:
        last = self.tools[-1] if self.tools else None
        return {
            "id": self.id, "role": self.role, "start": self.start,
            "end": self.end, "messages": self.messages,
            "tools": len(self.tools), "live": self.live,
            "parent": self.parent, "depth": self.depth,
            "start_ts": self.start_ts, "end_ts": self.end_ts,
            "last": last.summary if last else "",
            "last_kind": last.kind if last else "",
            "reported": bool(self.report),
        }


def _load(path: Path) -> list[dict]:
    recs = []
    with open(path, errors="replace") as fh:
        for line in fh:
            line = line.strip()
            if line:
                try:
                    recs.append(json.loads(line))
                except json.JSONDecodeError:
                    pass  # a record mid-write
    return recs


def role(dispatch: str) -> tuple[str, bool]:
    """(role, was it named explicitly) from the dispatch prompt.

    Never returns dispatch text as a label: an unnamed dispatch is "agent".
    """
    m = re.search(r"You are (?:the |a |an )?([A-Za-z][A-Za-z /-]{2,40}?)\s+"
                  r"(?:agent|sub-?agent)", dispatch)
    if m:
        return m.group(1).strip(), True
    return "agent", False


def meta_type(path: Path) -> str | None:
    """`agentType` from the `agent-<id>.meta.json` beside a transcript,
    plugin prefix stripped (`ouro:developer` -> `developer`)."""
    try:
        meta = json.loads(path.with_name(path.stem + ".meta.json").read_text())
    except (OSError, ValueError):
        return None
    kind = meta.get("agentType") if isinstance(meta, dict) else None
    if not isinstance(kind, str) or not kind.strip():
        return None
    return kind.strip().rsplit(":", 1)[-1] or None


def agent_label(path: Path, dispatch: str) -> tuple[str, bool]:
    """(label, named): agent type from meta, else a role the dispatch named,
    else "agent". Never dispatch text."""
    kind = meta_type(path)
    if kind:
        return kind, True
    return role(dispatch)


def number_repeats(items, get, put) -> None:
    """Suffix repeated labels with ` #2`, ` #3`, ... in the order given."""
    count: dict[str, int] = {}
    for it in items:
        label = get(it)
        count[label] = count.get(label, 0) + 1
        if count[label] > 1:
            put(it, f"{label} #{count[label]}")


def _summarize(name: str, inp) -> tuple[str, str]:
    """(one-line subject, full detail) for a tool call.

    The subject carries no tool name -- the kind chip already says what the
    call was, so repeating it costs a third of the row's width.
    """
    if not isinstance(inp, dict):
        return "", str(inp)[:4000]
    detail = json.dumps(inp, indent=2)[:8000]
    for key in ("description", "file_path", "command", "pattern", "prompt", "url"):
        v = inp.get(key)
        if isinstance(v, str) and v.strip():
            return " ".join(v.split())[:160], detail
    return "", detail


def _results(recs: list[dict]) -> dict[str, str]:
    """tool_use_id -> a short first slice of what the call returned."""
    out: dict[str, str] = {}
    for r in recs:
        content = r.get("message", {}).get("content")
        if not isinstance(content, list):
            continue
        for b in content:
            if not isinstance(b, dict) or b.get("type") != "tool_result":
                continue
            body = b.get("content", "")
            if isinstance(body, list):
                body = "\n".join(x.get("text", "") for x in body
                                 if isinstance(x, dict) and x.get("type") == "text")
            body = (body or "").strip()
            if body:
                out[b.get("tool_use_id", "")] = body[:RESULT_CHARS]
    return out


def _tools(recs: list[dict]) -> list[ToolCall]:
    results = _results(recs)
    out = []
    for r in recs:
        content = r.get("message", {}).get("content")
        if not isinstance(content, list):
            continue
        for b in content:
            if isinstance(b, dict) and b.get("type") == "tool_use":
                name = b.get("name", "?")
                summary, detail = _summarize(name, b.get("input", {}))
                out.append(ToolCall(
                    time=_clock(r.get("timestamp", "")),
                    name=name,
                    kind=TOOL_KINDS.get(name, "other"),
                    summary=summary,
                    detail=detail,
                    result=results.get(b.get("id", ""), ""),
                ))
    return out


def _spawn_prompts(recs: list[dict]) -> list[str]:
    """Prompts this agent used to spawn children."""
    out = []
    for r in recs:
        content = r.get("message", {}).get("content")
        if not isinstance(content, list):
            continue
        for b in content:
            if (isinstance(b, dict) and b.get("type") == "tool_use"
                    and b.get("name") in SPAWN_TOOLS):
                p = (b.get("input") or {}).get("prompt")
                if isinstance(p, str) and p.strip():
                    out.append(p.strip())
    return out


def load_agents(session_dir: Path) -> list[Agent]:
    """Every agent in a session, ordered as a depth-first tree."""
    raw = []
    for f in sorted(session_dir.glob("agent-*.jsonl")):
        recs = _load(f)
        if recs:
            raw.append((f, recs))
    raw.sort(key=lambda p: p[1][0].get("timestamp", ""))

    now = time.time()
    agents: list[Agent] = []
    spawns: dict[str, list[str]] = {}

    for f, recs in raw:
        dispatch = text(recs[0].get("message", {})).strip()
        report = next((text(r["message"]) for r in reversed(recs)
                       if r.get("type") == "assistant"
                       and text(r.get("message", {})).strip()), "").strip()
        aid = recs[0].get("agentId") or f.stem
        label, named = agent_label(f, dispatch)
        agents.append(Agent(
            id=aid,
            role=label,
            named=named,
            path=str(f),
            start=_clock(recs[0].get("timestamp", "")),
            end=_clock(recs[-1].get("timestamp", "")),
            messages=len(recs),
            tools=_tools(recs),
            dispatch=dispatch,
            report=report,
            live=(now - f.stat().st_mtime) < LIVE_AFTER_SECONDS,
            start_ts=_epoch(recs[0].get("timestamp", "")),
            end_ts=_epoch(recs[-1].get("timestamp", "")),
        ))
        spawns[aid] = _spawn_prompts(recs)

    _link(agents, spawns)
    ordered = _tree_order(agents)

    # A root agent that spawned others and never named itself IS the
    # orchestrator; its dispatch is the user's own sentence, which makes a
    # poor label ("Run the full agent pipeline on PT-185 in the Tra").
    for a in ordered:
        if a.depth == 0 and not a.named and any(k.parent == a.id for k in ordered):
            a.role = "Orchestrator"
    number_repeats(sorted(ordered, key=lambda a: (a.start_ts, a.id)),
                   lambda a: a.role, lambda a, v: setattr(a, "role", v))
    return ordered


def _link(agents: list[Agent], spawns: dict[str, list[str]]) -> None:
    """Attach each agent to the parent whose spawn prompt matches its dispatch."""
    for child in agents:
        head = child.dispatch[:200]
        if not head:
            continue
        for parent in agents:
            if parent.id == child.id:
                continue
            if any(p[:200] == head for p in spawns.get(parent.id, [])):
                child.parent = parent.id
                break


def _tree_order(agents: list[Agent]) -> list[Agent]:
    by_parent: dict[str | None, list[Agent]] = {}
    for a in agents:
        by_parent.setdefault(a.parent, []).append(a)
    known = {a.id for a in agents}
    roots = [a for a in agents if a.parent is None or a.parent not in known]

    ordered: list[Agent] = []

    def walk(node: Agent, depth: int) -> None:
        node.depth = depth
        ordered.append(node)
        for kid in sorted(by_parent.get(node.id, []), key=lambda x: x.start):
            walk(kid, depth + 1)

    for r in sorted(roots, key=lambda x: x.start):
        walk(r, 0)
    for a in agents:              # safety net: never drop an agent
        if a not in ordered:
            ordered.append(a)
    return ordered


def find(agents: list[Agent], needle: str) -> Agent | None:
    n = needle.lower()
    hits = [a for a in agents if n in a.id.lower() or n in a.role.lower()]
    return hits[-1] if hits else None
