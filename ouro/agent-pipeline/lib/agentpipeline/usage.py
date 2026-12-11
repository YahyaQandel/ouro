"""Token usage per agent: `ouro usage`.

Streams subagent transcripts once, counting each API message a single time
(Claude Code writes one message over several lines, all sharing `message.id`).
Memory is O(unique message ids), never O(file size). Only numbers and agent
labels leave this module; no transcript text is ever returned.
"""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path

from . import locate, tasks as tasks_mod, transcripts

# Input-token-equivalent weights: a relative cost figure, not billing.
WEIGHTS = {"input": 1.0, "cache_read": 0.1, "cache_write": 1.25, "output": 5.0}
TOOL_CHARS_PER_TOKEN = 4


class UsageError(Exception):
    """A selection that matches nothing; the CLI turns it into an exit."""


def weighted(u: dict) -> float:
    return sum(u.get(k, 0) * w for k, w in WEIGHTS.items())


def human(n: int) -> str:
    if n < 1000:
        return str(n)
    if round(n / 1000, 1) < 1000:
        return f"{n / 1000:.1f}k"
    return f"{n / 1_000_000:.1f}M"


@dataclasses.dataclass(frozen=True)
class AgentUsage:
    agent_id: str
    label: str
    session: str
    start_ts: float = 0.0
    turns: int = 0
    ctx_first: int = 0
    ctx_sum: int = 0
    ctx_peak: int = 0
    tool_chars: int = 0
    input: int = 0
    cache_read: int = 0
    cache_write: int = 0
    output: int = 0
    skipped_lines: int = 0

    @property
    def ctx_avg(self) -> int:
        return self.ctx_sum // self.turns if self.turns else 0

    @property
    def tool_out(self) -> int:
        return self.tool_chars // TOOL_CHARS_PER_TOKEN

    @property
    def total_tokens(self) -> int:
        return self.input + self.cache_read + self.cache_write + self.output

    @property
    def weighted(self) -> float:
        return weighted(dataclasses.asdict(self))


@dataclasses.dataclass
class Selection:
    key: str | None
    label: str
    sessions: list[Path]
    searched: list[Path]


@dataclasses.dataclass(frozen=True)
class Report:
    key: str | None
    sessions: list[str]
    agents: list[AgentUsage]

    @property
    def most_expensive(self) -> AgentUsage | None:
        return max(self.agents, key=lambda r: r.weighted, default=None)

    @property
    def totals(self) -> dict:
        t = _totals(self.agents)
        top = self.most_expensive
        t["most_expensive"] = ({"label": top.label, "weighted": round(top.weighted, 1)}
                               if top else None)
        return t


def _count(value) -> int:
    """A usage token count; anything but a real int counts as 0."""
    return value if isinstance(value, int) and not isinstance(value, bool) else 0


def _result_chars(block: dict) -> int:
    c = block.get("content", "")
    if isinstance(c, str):
        return len(c)
    if isinstance(c, list):
        return sum(len(b.get("text", "")) for b in c
                   if isinstance(b, dict) and isinstance(b.get("text"), str))
    return 0


def _meta_type(path: Path) -> str | None:
    """`agentType` from the `agent-<id>.meta.json` beside a transcript."""
    try:
        meta = json.loads(path.with_name(path.stem + ".meta.json").read_text())
    except (OSError, ValueError):
        return None
    kind = meta.get("agentType") if isinstance(meta, dict) else None
    if not isinstance(kind, str) or not kind.strip():
        return None
    return kind.strip().rsplit(":", 1)[-1] or None


def _label(path: Path, msg: dict) -> str:
    """Agent type from meta, else a role the dispatch named; never its text."""
    kind = _meta_type(path)
    if kind:
        return kind
    role, named = transcripts._role(transcripts._text(msg))
    return role if named else "agent"


def parse_file(path: Path) -> AgentUsage:
    agent_id = path.stem.removeprefix("agent-")
    label = "agent"
    session = path.parent.parent.name
    start_ts = 0.0
    turns = ctx_first = ctx_sum = ctx_peak = tool_chars = skipped = 0
    input_ = cache_read = cache_write = output = 0
    seen: set[str] = set()
    first = True
    with open(path, errors="replace") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                skipped += 1
                continue
            if not isinstance(rec, dict):
                continue
            msg = rec.get("message")
            msg = msg if isinstance(msg, dict) else {}
            if first:
                first = False
                label = _label(path, msg)
                start_ts = transcripts._epoch(rec.get("timestamp", ""))
                agent_id = rec.get("agentId") or agent_id
                session = rec.get("sessionId") or session
            kind = rec.get("type")
            if kind == "assistant":
                mid = msg.get("id") or rec.get("uuid")
                if mid is None or mid in seen:
                    continue
                seen.add(mid)
                use = msg.get("usage")
                use = use if isinstance(use, dict) else {}
                inp = _count(use.get("input_tokens"))
                rd = _count(use.get("cache_read_input_tokens"))
                wr = _count(use.get("cache_creation_input_tokens"))
                out = _count(use.get("output_tokens"))
                ctx = inp + rd + wr
                if turns == 0:
                    ctx_first = ctx
                turns += 1
                ctx_sum += ctx
                ctx_peak = max(ctx_peak, ctx)
                input_ += inp
                cache_read += rd
                cache_write += wr
                output += out
            elif kind == "user" and isinstance(msg.get("content"), list):
                for b in msg["content"]:
                    if isinstance(b, dict) and b.get("type") == "tool_result":
                        tool_chars += _result_chars(b)
    return AgentUsage(
        agent_id=agent_id, label=label, session=session, start_ts=start_ts,
        turns=turns, ctx_first=ctx_first, ctx_sum=ctx_sum, ctx_peak=ctx_peak,
        tool_chars=tool_chars, input=input_, cache_read=cache_read,
        cache_write=cache_write, output=output, skipped_lines=skipped)


def select(cfg, session: str | None, task: str | None) -> Selection:
    searched = locate.config_dirs(cfg)
    if session:
        sd = locate.resolve_session(cfg, session)
        if not sd:
            raise UsageError(f"No session matching {session!r}.\n"
                             + locate.searched_line(searched))
        return Selection(None, sd.parent.name, [sd], searched)
    t = tasks_mod.resolve(cfg, task)
    if not t:
        raise UsageError((f"No task matching {task!r}." if task else
                          f"No tasks found for {cfg.name} ({cfg.root}).")
                         + "\n" + locate.searched_line(searched))
    if not t.sessions:
        raise UsageError(f"Task {t.key} has no agent transcripts "
                         f"(no session joined to it).\n"
                         + locate.searched_line(searched))
    return Selection(t.key, t.label, list(t.sessions), searched)


def agent_files(sessions: list[Path]) -> list[Path]:
    """Agent transcripts across sessions; one copy per (session id, file name)."""
    best: dict[tuple[str, str], Path] = {}
    for sd in sessions:
        for f in sd.glob("agent-*.jsonl"):
            key = (sd.parent.name, f.name)
            try:
                size = f.stat().st_size
            except OSError:
                continue
            if key not in best or size > best[key].stat().st_size:
                best[key] = f
    return list(best.values())


def _totals(rows: list[AgentUsage]) -> dict:
    t = {k: sum(getattr(r, k) for r in rows)
         for k in ("turns", "tool_out", "input", "cache_read", "cache_write", "output")}
    t["total_tokens"] = (t["input"] + t["cache_read"] + t["cache_write"]
                         + t["output"])
    t["weighted"] = weighted(t)
    return t


def collect(sel: Selection) -> Report:
    rows = [parse_file(f) for f in agent_files(sel.sessions)]
    rows.sort(key=lambda r: (r.start_ts, r.agent_id))
    count: dict[str, int] = {}
    labelled = []
    for r in rows:
        count[r.label] = count.get(r.label, 0) + 1
        if count[r.label] > 1:
            r = dataclasses.replace(r, label=f"{r.label} #{count[r.label]}")
        labelled.append(r)
    rows = labelled
    sessions = sorted({r.session for r in rows} or {s.parent.name for s in sel.sessions})
    return Report(sel.key, sessions, rows)


def to_json(rep: Report) -> dict:
    agents = []
    for r in rep.agents:
        agents.append({
            "agent_id": r.agent_id, "label": r.label, "session": r.session,
            "turns": r.turns, "ctx_first": r.ctx_first, "ctx_avg": r.ctx_avg,
            "ctx_peak": r.ctx_peak, "tool_out": r.tool_out, "input": r.input,
            "cache_read": r.cache_read, "cache_write": r.cache_write,
            "output": r.output, "total_tokens": r.total_tokens,
            "weighted": round(r.weighted, 1), "skipped_lines": r.skipped_lines,
        })
    totals = dict(rep.totals)
    totals["weighted"] = round(totals["weighted"], 1)
    return {"task": rep.key, "sessions": rep.sessions, "weights": WEIGHTS,
            "tool_out_unit": "approx_tokens_chars_div_4",
            "agents": agents, "totals": totals}


def render_table(rep: Report, dim: str = "", bold: str = "", reset: str = "") -> str:
    heads = ["AGENT", "TURNS", "CTX FIRST", "CTX AVG", "CTX PEAK", "TOOL OUT",
             "OUTPUT", "TOTAL", "WEIGHTED"]

    def cells(label, turns, first, avg, peak, tool, out, total, w):
        return [label, str(turns),
                human(first) if turns else "-", human(avg) if turns else "-",
                human(peak) if turns else "-", human(tool), human(out),
                human(total), human(int(round(w)))]

    body = [cells(r.label, r.turns, r.ctx_first, r.ctx_avg, r.ctx_peak,
                  r.tool_out, r.output, r.total_tokens, r.weighted)
            for r in rep.agents]
    t = rep.totals
    body.append(["TOTAL", str(t["turns"]), "", "", "", human(t["tool_out"]),
                 human(t["output"]), human(t["total_tokens"]),
                 human(int(round(t["weighted"])))])
    widths = [max(len(row[i]) for row in [heads, *body]) for i in range(len(heads))]

    def fmt(row):
        return (row[0].ljust(widths[0]) + "".join(
            "  " + c.rjust(w) for c, w in zip(row[1:], widths[1:])))

    lines = [bold + fmt(heads) + reset, *(fmt(r) for r in body[:-1]),
             dim + fmt(body[-1]) + reset, ""]
    lines.append(f"{dim}weighted = input*1 + cache read*0.1 + cache write*1.25 + "
                 f"output*5, in input-token equivalents; a relative figure, not "
                 f"billing.{reset}")
    lines.append(f"{dim}Tool out is approximate (characters / 4). Live agents may "
                 f"lag by the turn in flight.{reset}")
    return "\n".join(lines)
