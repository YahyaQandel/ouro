import json
import tempfile
import unittest
from pathlib import Path

from lib.agentpipeline import usage
from tests.fixtures import (dispatch_line as D, usage_of as U, tool_result_line
                            as TR, tool_use_line as TU, write_jsonl)


class Classify(unittest.TestCase):
    def test_tool_names(self):
        for name, want in (("Read", "read"), ("Grep", "search"),
                           ("Glob", "search"), ("Bash", "command"),
                           ("Edit", "edit"), ("Write", "edit"),
                           ("MultiEdit", "edit"), ("Task", "other"),
                           ("mcp__easel__draw", "other"), (None, "other")):
            with self.subTest(name=name):
                self.assertEqual(usage.classify(name, {}), want)

    def test_bash_commands(self):
        for cmd, want in (("cat a.py", "read"), ("head -20 a.py", "read"),
                          ("sed -n '1,5p' a.py", "read"),
                          ("sed -i s/a/b/ a.py", "command"),
                          ("grep -rn foo .", "search"), ("rg foo", "search"),
                          ("find . -name x", "search"), ("ls -la", "search"),
                          ("cd lib && grep foo x", "search"),
                          ("/usr/bin/cat a", "read"),
                          ("git diff | head", "command"),
                          ("python3 -m unittest -q", "command"),
                          ("", "command")):
            with self.subTest(cmd=cmd):
                self.assertEqual(usage.classify("Bash", {"command": cmd}), want)

    def test_bash_without_usable_input_is_command(self):
        for inp in (None, {}, {"command": 5}, "ls"):
            with self.subTest(inp=inp):
                self.assertEqual(usage.classify("Bash", inp), "command")


class Breakdown(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path = Path(d.name) / "s1" / "subagents" / "agent-a1.jsonl"

    def parse(self, records):
        write_jsonl(self.path, records)
        return usage.parse_file(self.path)

    def records(self):
        return [D(),
                TU("m1", "t1", "Read", {"file_path": "a"}, U(1, 0, 0, 1)),
                TR("t1", 400),
                TU("m2", "t2", "Bash", {"command": "grep -rn x ."}, U(1, 0, 0, 1)),
                TR("t2", 200),
                TU("m3", "t3", "Bash", {"command": "pytest -q"}, U(1, 0, 0, 1)),
                TR("t3", 200),
                TU("m4", "t4", "Edit", {}, U(1, 0, 0, 1)), TR("t4", 100),
                TU("m5", "t5", "mcp__x__y", {}, U(1, 0, 0, 1)), TR("t5", 100)]

    def test_chars_and_calls_per_category(self):
        u = self.parse(self.records())
        self.assertEqual(u.cat_chars, {"read": 400, "search": 200, "command": 200,
                                       "edit": 100, "other": 100})
        self.assertEqual(u.cat_calls, dict.fromkeys(usage.CATEGORIES, 1)
                         | {"read": 1})

    def test_tool_use_on_a_repeated_message_line_is_still_seen(self):
        # Claude Code splits one message over lines sharing message.id.
        recs = [D(), TU("m1", "t1", "Read", {}, U(1, 0, 0, 1)),
                TU("m1", "t2", "Grep", {}, U(1, 0, 0, 1)),
                TR("t1", 40), TR("t2", 40)]
        u = self.parse(recs)
        self.assertEqual(u.turns, 1)
        self.assertEqual((u.cat_calls["read"], u.cat_calls["search"]), (1, 1))

    def test_unmatched_result_counts_as_other(self):
        u = self.parse([D(), TR("nope", 80)])
        self.assertEqual(u.cat_chars["other"], 80)

    def test_shares_sum_to_one_and_empty_is_zero(self):
        b = usage._breakdown(self.parse(self.records()).cat_chars,
                             self.parse(self.records()).cat_calls)
        self.assertEqual(b["read"], {"tokens": 100, "calls": 1, "share": 0.4})
        self.assertAlmostEqual(sum(v["share"] for v in b.values()), 1.0, delta=0.01)
        empty = self.parse([D()])
        self.assertEqual(usage._breakdown(empty.cat_chars, empty.cat_calls)
                         ["read"]["share"], 0.0)

    def test_json_and_table_carry_breakdown(self):
        u = self.parse(self.records())
        rep = usage.Report("GH-1", ["s1"], [u], usage._sum([u]))
        data = usage.to_json(rep)
        self.assertEqual(data["agents"][0]["categories"]["read"]["share"], 0.4)
        self.assertEqual(data["totals"]["categories"]["search"]["tokens"], 50)
        json.dumps(data)
        table = usage.render_table(rep)
        self.assertIn("TOOL OUTPUT SHARE", table)
        self.assertIn("40%", table)
        row = [l for l in table.splitlines() if l.startswith("  TOTAL")]
        self.assertEqual(len(row), 1)

    def test_table_without_tool_output_shows_dashes(self):
        u = self.parse([D()])
        table = usage.render_table(usage.Report(None, [], [u], usage._sum([u])))
        self.assertIn("-", [l for l in table.splitlines()
                            if l.startswith("  TOTAL")][0].split())


if __name__ == "__main__":
    unittest.main()
