"""Terminal front-end: `pipeline agents|show|follow|web|runs`."""

from __future__ import annotations

import argparse
import json
import sys
import time

from . import (config, locate, resume as resume_mod, runs as runs_mod,
               tasks as tasks_mod, transcripts, usage as usage_mod, web)

DIM, BOLD, CYAN, YELLOW, GREEN, RESET = (
    "\033[2m", "\033[1m", "\033[36m", "\033[33m", "\033[32m", "\033[0m",
)


def _session(cfg, args):
    sd = locate.resolve_session(cfg, getattr(args, "session", None))
    if not sd:
        sys.exit(f"No agent transcripts found for {cfg.name} ({cfg.root}).\n"
                 f"Searched: {', '.join(str(d) for d in locate.config_dirs(cfg)) or 'nothing'}")
    return sd


def _task(cfg, args):
    """The task being inspected: --task if given, else the most recent."""
    key = getattr(args, "task", None)
    t = tasks_mod.resolve(cfg, key)
    if not t:
        sys.exit(f"No task matching {key!r}." if key else
                 f"No tasks found for {cfg.name} ({cfg.root}).")
    return t


def _agents(cfg, args):
    """Agents for the selected task, falling back to a raw session."""
    if getattr(args, "session", None):
        return transcripts.load_agents(_session(cfg, args)), None
    t = _task(cfg, args)
    return tasks_mod.agents_of(t), t


def cmd_agents(cfg, args):
    agents, t = _agents(cfg, args)
    where = (f"{BOLD}{CYAN}{t.key}{RESET} {DIM}· {t.label} · "
             f"{len(t.sessions)} session(s){RESET}") if t else \
            f"{BOLD}{CYAN}{cfg.name}{RESET}"
    print(where + "\n")
    print(BOLD + f"{'START':<9}{'END':<9}{'ID':<9}{'AGENT':<32}"
                 f"{'MSGS':>5}{'TOOLS':>6}  {'STATE':<7}LAST ACTIVITY" + RESET)
    for a in agents:
        label = ("  " * a.depth + ("└ " if a.depth else "") + a.role)[:31]
        state = f"{GREEN}live{RESET}   " if a.live else f"{DIM}done{RESET}   "
        print(f"{a.start:<9}{a.end:<9}{a.id[:8]:<9}{label:<32}"
              f"{a.messages:>5}{len(a.tools):>6}  {state}{((a.tools[-1].name + ': ' + a.tools[-1].summary) if a.tools else '-')[:58]}")
    print(f"\n{DIM}Detail: pipeline show <id|name>   ·   Dashboard: pipeline web{RESET}")


def cmd_show(cfg, args):
    agents, _ = _agents(cfg, args)
    a = transcripts.find(agents, args.agent)
    if not a:
        sys.exit(f"No agent matching {args.agent!r}. Try: pipeline agents")
    print(f"{BOLD}{CYAN}{a.role}{RESET} {DIM}({a.id}){RESET}")
    print(f"{DIM}{a.path}{RESET}\n")
    print(f"{BOLD}{YELLOW}━━━ DISPATCH (parent → {a.role}) ━━━{RESET}\n")
    print(a.dispatch)
    if args.tools:
        print(f"\n{BOLD}{YELLOW}━━━ ACTIVITY ━━━{RESET}\n")
        for t in a.tools:
            print(f"{DIM}{t.time}{RESET}  {DIM}{t.kind:<7}{RESET}{t.name}: {t.summary}")
    print(f"\n{BOLD}{YELLOW}━━━ REPORT ({a.role} → parent) ━━━{RESET}\n")
    print(a.report or f"{DIM}(still running — no report yet){RESET}")


def cmd_follow(cfg, args):
    sd = _session(cfg, args)
    print(f"{BOLD}{CYAN}Following {cfg.name}{RESET} {DIM}(ctrl-c to stop){RESET}")
    seen, current = set(), None
    while True:
        agents = transcripts.load_agents(sd)
        active = [a for a in agents if a.live] or agents[-1:]
        for a in active:
            if a.id != current:
                current = a.id
                print(f"\n{BOLD}{YELLOW}━━━ {a.role} ({a.id[:8]}) ━━━{RESET}\n")
            for t in a.tools:
                key = (a.id, t.time, t.name, t.summary)
                if key not in seen:
                    seen.add(key)
                    print(f"{DIM}{t.time}{RESET}  {DIM}{t.kind:<7}{RESET}{t.name}: {t.summary}")
        time.sleep(2)


def cmd_runs(cfg, args):
    found = runs_mod.runs(cfg)
    if not found:
        sys.exit(f"No runs under {cfg.run_dir}")
    for r in found:
        marker = f"{GREEN}*{RESET}" if r == found[0] else " "
        arts = runs_mod.artifacts(cfg, r)
        print(f"{marker} {r.name:<40}{len(arts):>3} artifacts")


def cmd_tasks(cfg, args):
    found = tasks_mod.index(cfg)
    if not found:
        sys.exit(f"No tasks found under {cfg.run_dir} or in any session.")
    print(BOLD + f"{'TASK':<10}{'RUN':<36}{'SESS':>5}{'AGENTS':>7}  STATE" + RESET)
    for t in found:
        agents = tasks_mod.agents_of(t)
        live = [a for a in agents if a.live]
        state = f"{GREEN}running{RESET} — " + ", ".join(a.role for a in live) \
            if live else f"{DIM}idle{RESET}"
        print(f"{t.key:<10}{(t.run.name if t.run else '—'):<36}"
              f"{len(t.sessions):>5}{len(agents):>7}  {state}")
    print(f"\n{DIM}Brief for a fresh session: pipeline resume <TASK>{RESET}")


def cmd_resume(cfg, args):
    t = tasks_mod.resolve(cfg, args.task_key)
    if not t:
        sys.exit(f"No task matching {args.task_key!r}. Try: pipeline tasks")
    text = resume_mod.brief(cfg, t)
    if args.write and t.run:
        out = t.run / "resume-brief.md"
        out.write_text(text)
        print(f"{GREEN}wrote{RESET} {out}")
    else:
        print(text)


def cmd_usage(cfg, args):
    agents, t = _agents(cfg, args)
    rows = usage_mod.of_agents(agents)
    tot = usage_mod.totals(rows)
    if args.json:
        print(json.dumps({"task": t.key if t else None,
                          "agents": [r.to_dict() for r in rows], "totals": tot}))
        return
    print((f"{BOLD}{CYAN}{t.key}{RESET} {DIM}· {t.label}{RESET}" if t
           else f"{BOLD}{CYAN}{cfg.name}{RESET}") + "\n")
    print(BOLD + f"{'ID':<9}{'AGENT':<28}{'TURNS':>6}{'FIRST':>8}{'AVG CTX':>9}"
                 f"{'PEAK':>9}{'TOOL OUT':>10}{'OUTPUT':>9}{'TOTAL':>13}{'COST U':>12}" + RESET)
    for r in rows:
        print(f"{r.id[:8]:<9}{r.role[:27]:<28}{r.turns:>6}{r.first_context:>8,}"
              f"{r.avg_context:>9,}{r.peak_context:>9,}{r.tool_output:>10,}"
              f"{r.output:>9,}{r.total:>13,}{r.cost_units:>12,}")
    print(BOLD + f"{'TOTAL':<9}{str(tot['agents']) + ' agents':<28}{tot['turns']:>6}{'':>8}"
                 f"{tot['avg_context']:>9,}{'':>9}{tot['tool_output']:>10,}"
                 f"{tot['output']:>9,}{tot['total']:>13,}{tot['cost_units']:>12,}" + RESET)
    print(f"\n{DIM}Cost units weigh cache reads 0.1x, cache writes 1.25x, output 5x "
          f"(relative to input). They compare runs; they are not a price.{RESET}")


def cmd_config(cfg, args):
    """Resolved config values, so shell scripts share one source of truth."""
    if args.get:
        print(cfg.get(args.get))
    else:
        for key in ("name", "root", "run_dir", "status_file", "memory_dir",
                    "port", "slug"):
            print(f"{key:<12} {cfg.get(key)}")


def cmd_web(cfg, args):
    web.serve(cfg, task=args.task, session=args.session,
              port=args.port, open_browser=not args.no_open)


def main(argv=None):
    p = argparse.ArgumentParser(prog="pipeline",
                                description="Inspect agent-pipeline runs "
                                            "(generic; configured by pipeline.toml)")
    p.add_argument("--task", help="task key, e.g. ABC-123 (default: most recent)")
    p.add_argument("--session", help="raw session id prefix, bypassing the task join")
    sub = p.add_subparsers(dest="cmd")

    sub.add_parser("agents", help="table of agents in the run (default)")

    s = sub.add_parser("show", help="dispatch prompt + report for one agent")
    s.add_argument("agent", help="agent id prefix or role name")
    s.add_argument("-t", "--tools", action="store_true", help="full tool timeline")

    sub.add_parser("follow", help="stream the active agent's activity")
    sub.add_parser("runs", help="list run directories")
    sub.add_parser("tasks", help="every task, with its run and sessions")

    rs = sub.add_parser("resume", help="summarised brief for continuing a task")
    rs.add_argument("task_key", metavar="TASK", help="task key, e.g. ABC-123")
    rs.add_argument("--write", action="store_true",
                    help="save to <run>/resume-brief.md instead of printing")

    us = sub.add_parser("usage", help="token usage per agent, from the transcripts")
    us.add_argument("--json", action="store_true", help="machine-readable, for the reflection episode")

    c = sub.add_parser("config", help="show resolved config (used by the shell scripts)")
    c.add_argument("--get", metavar="KEY", help="print one value")

    w = sub.add_parser("web", help="open the live dashboard")
    w.add_argument("--port", type=int, help="override configured port")
    w.add_argument("--no-open", action="store_true", help="don't open a browser")

    args = p.parse_args(argv)
    cfg = config.load()

    handlers = {"agents": cmd_agents, "show": cmd_show, "follow": cmd_follow,
                "runs": cmd_runs, "web": cmd_web, "config": cmd_config,
                "tasks": cmd_tasks, "resume": cmd_resume, "usage": cmd_usage}
    try:
        handlers.get(args.cmd or "agents", cmd_agents)(cfg, args)
    except KeyboardInterrupt:
        print()
