"""End-to-end CLI tests for `pipeline usage` and the developer budget keys.

Each test runs the real entrypoint (bin/pipeline) in a subprocess, from inside
a temp project, with a temp HOME and CLAUDE_CONFIG_DIR. Transcripts are
hand-made and invented; no real transcript content is used anywhere.

Expected numbers are worked out by hand from the fixture values below, so a
change in the arithmetic, the labels or the layout fails here.
"""

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]          # agent-pipeline/
BIN = ROOT / "bin" / "pipeline"
SENTINEL = "SENTINEL_E2E_PAYLOAD"
ANSI = re.compile(r"\x1b\[[0-9;]*m")
NUM_COLS = 8                                        # table columns after AGENT
WEIGHTS = {"input": 1.0, "cache_read": 0.1, "cache_write": 1.25, "output": 5.0}

# Expected table rows for the GH-25 fixture (see seed_gh25).
EXPECTED_ROWS = [
    ["developer", "2", "1.1k", "1.6k", "2.1k", "1.0k", "22", "3.2k", "572"],
    ["developer #2", "1", "510", "510", "510", "0", "5", "515", "85"],
    ["tester", "1", "5", "5", "5", "0", "1", "6", "10"],
]
EXPECTED_TOTAL = ["TOTAL", "4", "1.0k", "28", "3.7k", "667"]
EXPECTED_HEADER = ["AGENT", "TURNS", "CTX", "FIRST", "CTX", "AVG", "CTX", "PEAK",
                   "TOOL", "OUT", "OUTPUT", "TOTAL", "WEIGHTED"]

# Expected JSON per agent for the GH-25 fixture (agent id -> figures).
EXPECTED_AGENTS = {
    "aaa111": {"label": "developer", "turns": 2, "ctx_first": 1108,
               "ctx_avg": 1580, "ctx_peak": 2052, "tool_out": 1000,
               "input": 152, "cache_read": 3000, "cache_write": 8,
               "output": 22, "total_tokens": 3182, "weighted": 572.0,
               "skipped_lines": 0},
    "bbb222": {"label": "developer #2", "turns": 1, "ctx_first": 510,
               "ctx_avg": 510, "ctx_peak": 510, "tool_out": 0,
               "input": 10, "cache_read": 500, "cache_write": 0,
               "output": 5, "total_tokens": 515, "weighted": 85.0,
               "skipped_lines": 0},
    "ccc333": {"label": "tester", "turns": 1, "ctx_first": 5,
               "ctx_avg": 5, "ctx_peak": 5, "tool_out": 0,
               "input": 5, "cache_read": 0, "cache_write": 0,
               "output": 1, "total_tokens": 6, "weighted": 10.0,
               "skipped_lines": 0},
}
EXPECTED_TOTALS = {"turns": 4, "tool_out": 1000, "input": 167,
                   "cache_read": 3500, "cache_write": 8, "output": 28,
                   "total_tokens": 3703, "weighted": 667.0,
                   "most_expensive": {"label": "developer", "weighted": 572.0}}


def user_dispatch(text, agent_id, session, ts):
    return {"type": "user", "timestamp": ts, "agentId": agent_id,
            "sessionId": session, "message": {"role": "user", "content": text}}


def turn(msg_id, ts, inp=0, read=0, write=0, out=0):
    return {"type": "assistant", "timestamp": ts,
            "message": {"id": msg_id, "role": "assistant",
                        "content": [{"type": "text", "text": "ok"}],
                        "usage": {"input_tokens": inp,
                                  "cache_read_input_tokens": read,
                                  "cache_creation_input_tokens": write,
                                  "output_tokens": out}}}


def tool_result(chars):
    return {"type": "user", "message": {"role": "user", "content": [
        {"type": "tool_result", "tool_use_id": "t1", "content": "x" * chars}]}}


def parse_table(out):
    """(header tokens, [label + 8 cells per agent row], TOTAL tokens)."""
    lines = [ANSI.sub("", line).rstrip() for line in out.splitlines()]
    head = next(i for i, line in enumerate(lines) if line.startswith("AGENT"))
    rows, total = [], None
    for line in lines[head + 1:]:
        if not line:
            break
        parts = line.split()
        if parts[0] == "TOTAL":
            total = parts
        else:
            rows.append([" ".join(parts[:-NUM_COLS]), *parts[-NUM_COLS:]])
    return lines[head].split(), rows, total


class E2E(unittest.TestCase):
    """A temp project, a temp HOME and two Claude config dirs, per test."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()
        self.home = self.tmp / "home"
        self.cfg_a = self.tmp / "cfgA"
        self.cfg_b = self.tmp / "cfgB"
        self.proj = self.tmp / "proj"
        for d in (self.home, self.proj, self.cfg_a / "projects",
                  self.cfg_b / "projects"):
            d.mkdir(parents=True)
        # Claude Code's slug for the project path: same rule as the toolkit.
        self.slug = str(self.proj).replace("/", "-").replace(".", "-")
        self.write_toml()

    def write_toml(self, project_lines="", tail="", search=()):
        text = ("[project]\n"
                'name = "e2e-proj"\n'
                "task_pattern = 'GH-\\d+'\n"
                f"{project_lines}"
                "[transcripts]\n"
                f"search = [{', '.join(json.dumps(str(d)) for d in search)}]\n"
                f"{tail}")
        (self.proj / "pipeline.toml").write_text(text)

    def agent(self, session, name, records, cfg=None, meta=None, raw_tail=""):
        """Write agent-<name>.jsonl (and its .meta.json) under a session."""
        sub = ((cfg or self.cfg_a) / "projects" / self.slug / session
               / "subagents")
        sub.mkdir(parents=True, exist_ok=True)
        body = "".join(json.dumps(r) + "\n" for r in records) + raw_tail
        (sub / f"agent-{name}.jsonl").write_text(body)
        if meta is not None:
            (sub / f"agent-{name}.meta.json").write_text(
                json.dumps({"agentType": meta}))

    def pipeline(self, *argv, cwd=None):
        env = {"PATH": os.environ.get("PATH", ""), "HOME": str(self.home),
               "CLAUDE_CONFIG_DIR": str(self.cfg_a),
               "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1"}
        return subprocess.run(
            [sys.executable, str(BIN), *argv], cwd=str(cwd or self.proj),
            env=env, capture_output=True, text=True, encoding="utf-8",
            timeout=60)

    def assertNoTraceback(self, res):
        self.assertNotIn("Traceback", res.stderr)
        self.assertNotIn("Traceback", res.stdout)

    def seed_gh25(self, cfg=None):
        """Task GH-25, session sess-1: developer, developer part 2, tester."""
        s = "sess-1"
        self.agent(s, "aaa111", [
            user_dispatch("You are the developer agent for GH-25.", "aaa111",
                          s, "2026-01-01T10:00:00Z"),
            turn("m1", "2026-01-01T10:00:01Z", 100, 1000, 8, 2),
            turn("m1", "2026-01-01T10:00:01Z", 100, 1000, 8, 2),  # streamed repeat
            tool_result(4000),
            turn("m2", "2026-01-01T10:00:03Z", 52, 2000, 0, 20),
        ], cfg=cfg, meta="agent-sdlc-pipeline:developer")
        self.agent(s, "bbb222", [
            user_dispatch("You are the developer agent for GH-25, part 2.",
                          "bbb222", s, "2026-01-01T11:00:00Z"),
            turn("m3", "2026-01-01T11:00:01Z", 10, 500, 0, 5),
        ], cfg=cfg, meta="agent-sdlc-pipeline:developer")
        self.agent(s, "ccc333", [
            user_dispatch("Review GH-25.", "ccc333", s,
                          "2026-01-01T12:00:00Z"),
            turn("m4", "2026-01-01T12:00:01Z", 5, 0, 0, 1),
        ], cfg=cfg, meta="agent-sdlc-pipeline:tester")

    def assert_gh25_json(self, data):
        self.assertEqual(data["task"], "GH-25")
        self.assertEqual(data["sessions"], ["sess-1"])
        self.assertEqual(data["weights"], WEIGHTS)
        self.assertEqual([a["agent_id"] for a in data["agents"]],
                         ["aaa111", "bbb222", "ccc333"])
        keys = next(iter(EXPECTED_AGENTS.values())).keys()
        for a in data["agents"]:
            want = EXPECTED_AGENTS[a["agent_id"]]
            self.assertEqual(a["session"], "sess-1")
            self.assertEqual({k: a[k] for k in keys}, want)
        self.assertEqual(data["totals"], EXPECTED_TOTALS)


class UsageTable(E2E):
    def test_default_and_task_flag_print_same_table(self):
        # Story 4 AC1/AC2, Story 5 AC1 (latest task), AC2 (--task).
        self.seed_gh25()
        default = self.pipeline("usage")
        explicit = self.pipeline("--task", "GH-25", "usage")
        for res in (default, explicit):
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertEqual(res.stderr, "")
            self.assertNoTraceback(res)
        self.assertEqual(default.stdout, explicit.stdout)
        self.assertIn("GH-25", ANSI.sub("", default.stdout))
        header, rows, total = parse_table(default.stdout)
        self.assertEqual(header, EXPECTED_HEADER)
        self.assertEqual(rows, EXPECTED_ROWS)
        self.assertEqual(total, EXPECTED_TOTAL)
        self.assertIn("not billing", default.stdout)


class UsageJson(E2E):
    def test_json_both_flag_orders_give_same_document(self):
        # Story 5 AC5: stdout is one JSON document; both flag orders work.
        self.seed_gh25()
        for argv in (("--task", "GH-25", "usage", "--json"),
                     ("usage", "--json", "--task", "GH-25")):
            with self.subTest(argv=argv):
                res = self.pipeline(*argv)
                self.assertEqual(res.returncode, 0, res.stderr)
                self.assertEqual(res.stderr, "")
                self.assertNoTraceback(res)
                self.assert_gh25_json(json.loads(res.stdout))

    def test_json_stdout_is_only_the_document(self):
        self.seed_gh25()
        res = self.pipeline("usage", "--json", "--task", "GH-25")
        self.assertEqual(res.returncode, 0)
        self.assertTrue(res.stdout.startswith("{"))
        self.assertTrue(res.stdout.endswith("}\n"))
        json.loads(res.stdout)          # raises if anything else is on stdout


class Selection(E2E):
    def test_session_flag_reports_only_that_session(self):
        # Story 5 AC3: --session reports that session only, whatever its task.
        self.seed_gh25()
        self.agent("sess-2", "ddd444", [
            user_dispatch("Unrelated follow-up for GH-26.", "ddd444", "sess-2",
                          "2026-01-02T09:00:00Z"),
            turn("z1", "2026-01-02T09:00:01Z", 7, 0, 0, 3),
        ], meta="agent-sdlc-pipeline:tester")
        res = self.pipeline("usage", "--session", "sess-2", "--json")
        self.assertEqual(res.returncode, 0, res.stderr)
        data = json.loads(res.stdout)
        self.assertIsNone(data["task"])
        self.assertEqual(data["sessions"], ["sess-2"])
        self.assertEqual([a["agent_id"] for a in data["agents"]], ["ddd444"])
        self.assertEqual(data["totals"]["turns"], 1)
        self.assertEqual(data["totals"]["weighted"], 22.0)   # 7*1 + 3*5

        # The GH-25 task never picks up sess-2.
        res = self.pipeline("usage", "--task", "GH-25", "--json")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertNotIn("ddd444", [a["agent_id"]
                                    for a in json.loads(res.stdout)["agents"]])

    def test_task_without_sessions_exits_1_naming_task(self):
        # Story 5 AC: --task with no sessions exits non-zero and names the task.
        self.seed_gh25()
        run = self.proj / ".scratch" / "GH-77-no-sessions"
        run.mkdir(parents=True)
        (run / "spec.md").write_text("# no transcripts yet\n")
        res = self.pipeline("usage", "--task", "GH-77")
        self.assertEqual(res.returncode, 1)
        self.assertEqual(res.stdout, "")
        self.assertIn("Task GH-77 has no agent transcripts", res.stderr)
        self.assertIn("Searched:", res.stderr)
        self.assertNoTraceback(res)

    def test_unknown_task_exits_1_naming_task(self):
        self.seed_gh25()
        res = self.pipeline("usage", "--task", "GH-999")
        self.assertEqual(res.returncode, 1)
        self.assertEqual(res.stdout, "")
        self.assertIn("No task matching 'GH-999'", res.stderr)
        self.assertNoTraceback(res)

    def test_unknown_session_exits_1_naming_session(self):
        # Story 5 AC: an unknown --session exits non-zero, naming the session.
        self.seed_gh25()
        res = self.pipeline("usage", "--session", "nope")
        self.assertEqual(res.returncode, 1)
        self.assertEqual(res.stdout, "")
        self.assertIn("No session matching 'nope'", res.stderr)
        self.assertIn("Searched:", res.stderr)
        self.assertNoTraceback(res)

    def test_session_in_two_config_dirs_counted_once(self):
        # Story 5 testing concern: one session visible through two config
        # dirs merges once, with no double counting.
        self.seed_gh25()
        self.seed_gh25(cfg=self.cfg_b)
        self.write_toml(search=[self.cfg_b])
        res = self.pipeline("--task", "GH-25", "usage", "--json")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assert_gh25_json(json.loads(res.stdout))


class Budgets(E2E):
    def test_developer_budget_defaults_without_budgets_section(self):
        # Story 1 AC1.
        for key, want in (("developer_turns", "35"),
                          ("developer_continuations", "4")):
            with self.subTest(key=key):
                res = self.pipeline("config", "--get", key)
                self.assertEqual(res.returncode, 0, res.stderr)
                self.assertEqual(res.stdout, want + "\n")
                self.assertEqual(res.stderr, "")

    def test_developer_turns_override_keeps_continuations_default(self):
        # Story 1 AC2.
        self.write_toml(tail="[project.budgets]\ndeveloper_turns = 20\n")
        res = self.pipeline("config", "--get", "developer_turns")
        self.assertEqual((res.returncode, res.stdout), (0, "20\n"))
        res = self.pipeline("config", "--get", "developer_continuations")
        self.assertEqual((res.returncode, res.stdout), (0, "4\n"))

    def test_zero_continuations_is_valid(self):
        self.write_toml(tail="[project.budgets]\ndeveloper_continuations = 0\n")
        res = self.pipeline("config", "--get", "developer_continuations")
        self.assertEqual((res.returncode, res.stdout), (0, "0\n"))


class BudgetErrors(E2E):
    def test_negative_continuations_exit_1_naming_key(self):
        # Story 1 AC3: an invalid budget is a clear error naming the key.
        self.write_toml(tail="[project.budgets]\ndeveloper_continuations = -1\n")
        for argv in (("config", "--get", "developer_turns"),
                     ("usage", "--json")):
            with self.subTest(argv=argv):
                res = self.pipeline(*argv)
                self.assertEqual(res.returncode, 1)
                self.assertEqual(res.stdout, "")
                self.assertIn("pipeline.toml: [project.budgets] "
                              "developer_continuations must be an integer >= 0",
                              res.stderr)
                self.assertNoTraceback(res)

    def test_non_table_budgets_exit_1_without_traceback(self):
        # TC-004 regression: `budgets = 5` used to raise AttributeError.
        self.write_toml(project_lines="budgets = 5\n")
        res = self.pipeline("config", "--get", "developer_turns")
        self.assertEqual(res.returncode, 1)
        self.assertEqual(res.stdout, "")
        self.assertIn("[project.budgets] must be a table", res.stderr)
        self.assertNoTraceback(res)


class NoTranscripts(E2E):
    def test_no_transcripts_exits_1_naming_searched_location(self):
        # Story 4 AC5: plain message, locations named, non-zero, no traceback.
        for argv in (("usage",), ("usage", "--json")):
            with self.subTest(argv=argv):
                res = self.pipeline(*argv)
                self.assertEqual(res.returncode, 1)
                self.assertEqual(res.stdout, "")
                self.assertIn("No tasks found", res.stderr)
                self.assertIn("Searched:", res.stderr)
                self.assertIn(str(self.cfg_a), res.stderr)
                self.assertNoTraceback(res)


class LabelPrivacy(E2E):
    def test_sentinel_and_home_paths_absent_from_table_and_json(self):
        # Story 6 / privacy: the usage output carries numbers and labels only.
        s = "sess-1"
        self.agent(s, "aaa111", [
            user_dispatch(f"You are the developer agent for GH-25 {SENTINEL}.",
                          "aaa111", s, "2026-01-01T10:00:00Z"),
            turn("m1", "2026-01-01T10:00:01Z", 10, 20, 30, 40),
        ])                                              # no meta: role only
        self.agent(s, "bbb222", [
            user_dispatch(f"Ticket GH-25. Working tree: {self.home}/{SENTINEL}/wt",
                          "bbb222", s, "2026-01-01T11:00:00Z"),
            turn("m2", "2026-01-01T11:00:01Z", 1, 2, 3, 4),
        ])                                              # no meta, unnamed dispatch
        table = self.pipeline("--task", "GH-25", "usage")
        js = self.pipeline("--task", "GH-25", "usage", "--json")
        for res in (table, js):
            self.assertEqual(res.returncode, 0, res.stderr)
            for text in (res.stdout, res.stderr):
                self.assertNotIn(SENTINEL, text)
                self.assertNotIn(str(self.tmp), text)
                self.assertNotIn("Working tree", text)
        self.assertEqual([a["label"] for a in json.loads(js.stdout)["agents"]],
                         ["developer", "agent"])


class Edge(E2E):
    def test_truncated_last_line_is_skipped_and_counted(self):
        # Edge case: a running agent's half-written last line is not fatal.
        self.agent("sess-1", "aaa111", [
            user_dispatch("You are the developer agent for GH-25.", "aaa111",
                          "sess-1", "2026-01-01T10:00:00Z"),
            turn("m1", "2026-01-01T10:00:01Z", 100, 0, 0, 10),
        ], meta="agent-sdlc-pipeline:developer",
            raw_tail='{"type": "assistant", "message": {"id": "m9", ')
        res = self.pipeline("--task", "GH-25", "usage", "--json")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(res.stderr, "")
        row = json.loads(res.stdout)["agents"][0]
        self.assertEqual(row["skipped_lines"], 1)
        self.assertEqual(row["turns"], 1)
        self.assertEqual(row["total_tokens"], 110)

    def test_token_figures_roll_over_to_millions(self):
        # TC-006: 999,999 must read 1.0M, not 1000.0k.
        self.agent("sess-1", "aaa111", [
            user_dispatch("You are the developer agent for GH-25.", "aaa111",
                          "sess-1", "2026-01-01T10:00:00Z"),
            turn("m1", "2026-01-01T10:00:01Z", 999_000, 0, 0, 0),
        ], meta="agent-sdlc-pipeline:developer")
        self.agent("sess-1", "bbb222", [
            user_dispatch("You are the developer agent for GH-25, part 2.",
                          "bbb222", "sess-1", "2026-01-01T11:00:00Z"),
            turn("m2", "2026-01-01T11:00:01Z", 999_999, 0, 0, 0),
        ], meta="agent-sdlc-pipeline:developer")
        res = self.pipeline("--task", "GH-25", "usage")
        self.assertEqual(res.returncode, 0, res.stderr)
        _, rows, _ = parse_table(res.stdout)
        self.assertEqual([rows[0][2], rows[0][7]], ["999.0k", "999.0k"])
        self.assertEqual([rows[1][2], rows[1][7]], ["1.0M", "1.0M"])

    def test_agent_without_usage_is_a_zero_row(self):
        # Edge case: zero turns shows dashes and zeros, never a crash.
        self.agent("sess-1", "aaa111", [
            user_dispatch("You are the developer agent for GH-25.", "aaa111",
                          "sess-1", "2026-01-01T10:00:00Z"),
        ], meta="agent-sdlc-pipeline:tester")
        res = self.pipeline("--task", "GH-25", "usage")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertNoTraceback(res)
        _, rows, _ = parse_table(res.stdout)
        self.assertEqual(rows, [["tester", "0", "-", "-", "-", "0", "0", "0", "0"]])
        res = self.pipeline("--task", "GH-25", "usage", "--json")
        row = json.loads(res.stdout)["agents"][0]
        self.assertEqual((row["turns"], row["ctx_avg"], row["ctx_first"],
                          row["weighted"]), (0, 0, 0, 0.0))


if __name__ == "__main__":
    unittest.main()
