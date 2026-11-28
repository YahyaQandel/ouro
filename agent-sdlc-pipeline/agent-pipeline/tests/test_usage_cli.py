import contextlib
import io
import json
import os
import unittest
from unittest import mock

from lib.agentpipeline import cli
from tests.fixtures import (Env, assistant_line as A, dispatch_line as D,
                            usage_of as U, user_result_line as R)

SENTINEL = "SENTINEL_SECRET_PAYLOAD"


def run(env, *argv):
    out = io.StringIO()
    with mock.patch("os.getcwd", return_value=str(env.root)), \
            mock.patch("pathlib.Path.cwd", return_value=env.root), \
            contextlib.redirect_stdout(out):
        cli.main(list(argv))
    return out.getvalue()


def seed(env):
    env.agent("s1", "a", [D(text=f"You are the developer agent GH-25 {SENTINEL}",
                            agent_id="a", ts="2026-01-01T10:00:00Z"),
                          A("m1", U(100, 50_000_000, 2000, 300)), R(4000)])
    env.agent("s1", "b", [D(text="You are the tester agent GH-25", agent_id="b",
                            ts="2026-01-01T11:00:00Z"),
                          A("m2", U(1, 2, 3, 4))])


class UsageCli(unittest.TestCase):
    def test_no_transcripts_exits_naming_locations(self):
        env = Env(self)
        with self.assertRaises(SystemExit) as cm:
            run(env, "usage")
        self.assertTrue(str(cm.exception))
        self.assertIn("Searched", str(cm.exception))

    def test_json_schema(self):
        env = Env(self)
        seed(env)
        data = json.loads(run(env, "--task", "GH-25", "usage", "--json"))
        self.assertEqual(data["task"], "GH-25")
        self.assertEqual(data["sessions"], ["s1"])
        self.assertEqual(data["weights"]["cache_read"], 0.1)
        row = data["agents"][0]
        for k in ("agent_id", "label", "session", "turns", "ctx_first", "ctx_avg",
                  "ctx_peak", "tool_out", "input", "cache_read", "cache_write",
                  "output", "total_tokens", "weighted", "skipped_lines"):
            self.assertIn(k, row)
        self.assertEqual(row["tool_out"], 1000)
        t = data["totals"]
        self.assertEqual(t["turns"], 2)
        self.assertEqual(t["most_expensive"]["label"], "developer")
        self.assertNotIn("ctx_avg", t)
        self.assertAlmostEqual(
            t["weighted"], sum(a["weighted"] for a in data["agents"]), delta=0.2)

    def test_session_flag_gives_null_task(self):
        env = Env(self)
        seed(env)
        data = json.loads(run(env, "--session", "s1", "--task", "GH-999",
                              "usage", "--json"))
        self.assertIsNone(data["task"])

    def test_table_aligned_and_no_message_content(self):
        env = Env(self)
        seed(env)
        out = run(env, "--task", "GH-25", "usage")
        self.assertNotIn(SENTINEL, out)
        self.assertIn("50.0M", out)
        self.assertIn("developer", out)
        self.assertIn("approx", out)
        lines = [l for l in out.splitlines() if l.startswith(("AGENT", "developer", "tester"))]
        self.assertEqual(len({len(l) for l in lines}), 1)

    def test_json_has_no_content_or_paths(self):
        env = Env(self)
        seed(env)
        out = run(env, "--task", "GH-25", "usage", "--json")
        self.assertNotIn(SENTINEL, out)
        self.assertNotIn(str(env.tmp), out)

    def test_bad_budget_config_exits_with_message(self):
        env = Env(self)
        (env.root / "pipeline.toml").write_text(
            "[project.budgets]\ndeveloper_turns = 1\n")
        with self.assertRaises(SystemExit) as cm:
            run(env, "config")
        self.assertIn("developer_turns", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
