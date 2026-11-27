"""Token usage per agent, read from the `usage` block of each model turn.

A turn resends the agent's whole context, so the figures that explain a
run's cost are how many turns each agent took and how large its context was
on each: a long agent costs roughly turns x average context. `cost_units`
weights each token class by its price relative to plain input (cache read
0.1x, cache write 1.25x, output 5x) so runs on the same model compare by
cost, not by raw count. It is not a currency amount.
"""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path

from .transcripts import Agent, _load

KEYS = ("input_tokens", "cache_creation_input_tokens",
        "cache_read_input_tokens", "output_tokens")
WEIGHTS = {"input_tokens": 1.0, "cache_creation_input_tokens": 1.25,
           "cache_read_input_tokens": 0.1, "output_tokens": 5.0}


@dataclasses.dataclass
class Usage:
    id: str
    role: str
    turns: int = 0
    first_context: int = 0
    avg_context: int = 0
    peak_context: int = 0
    tool_output: int = 0   # tokens of tool results read into context (chars/4)
    output: int = 0
    total: int = 0
    cost_units: int = 0

    def to_dict(self) -> dict:
        return dataclasses.asdict(self)


def measure(path: Path, agent_id: str = "", role: str = "") -> Usage:
    """Usage of one transcript. A message split over several records is
    counted once, by its message id."""
    u = Usage(id=agent_id or path.stem, role=role)
    sums = dict.fromkeys(KEYS, 0)
    seen: set[str] = set()
    context_sum = 0
    for rec in _load(path):
        msg = rec.get("message") or {}
        if rec.get("type") == "assistant" and msg.get("usage"):
            mid = msg.get("id") or rec.get("uuid", "")
            if mid in seen:
                continue
            seen.add(mid)
            turn = msg["usage"]
            for k in KEYS:
                sums[k] += turn.get(k) or 0
            ctx = sum(turn.get(k) or 0 for k in KEYS[:3])
            u.first_context = u.first_context or ctx
            u.peak_context = max(u.peak_context, ctx)
            context_sum += ctx
        elif rec.get("type") == "user" and isinstance(msg.get("content"), list):
            for block in msg["content"]:
                if isinstance(block, dict) and block.get("type") == "tool_result":
                    u.tool_output += len(json.dumps(block.get("content"))) // 4
    u.turns = len(seen)
    u.avg_context = context_sum // u.turns if u.turns else 0
    u.output = sums["output_tokens"]
    u.total = sum(sums.values())
    u.cost_units = int(sum(sums[k] * WEIGHTS[k] for k in KEYS))
    return u


def of_agents(agents: list[Agent]) -> list[Usage]:
    return [measure(Path(a.path), a.id, a.role) for a in agents]


def totals(rows: list[Usage]) -> dict:
    turns = sum(r.turns for r in rows)
    total = sum(r.total for r in rows)
    top = max(rows, key=lambda r: r.cost_units, default=None)
    return {
        "agents": len(rows),
        "turns": turns,
        "total": total,
        "cost_units": sum(r.cost_units for r in rows),
        "output": sum(r.output for r in rows),
        "tool_output": sum(r.tool_output for r in rows),
        "avg_context": (sum(r.avg_context * r.turns for r in rows) // turns) if turns else 0,
        "most_expensive": ({"id": top.id[:8], "role": top.role, "turns": top.turns,
                            "cost_units": top.cost_units} if top else None),
    }
