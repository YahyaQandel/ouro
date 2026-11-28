import tempfile
import unittest
from pathlib import Path

from lib.agentpipeline import usage
from tests.fixtures import (assistant_line as A, dispatch_line as D,
                            usage_of as U, user_result_line as R, write_jsonl,
                            write_meta)


class Parse(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.addCleanup(self.d.cleanup)
        self.path = Path(self.d.name) / "s1" / "subagents" / "agent-a1.jsonl"

    def parse(self, records, **kw):
        write_jsonl(self.path, records, **kw)
        return usage.parse_file(self.path)

    def test_dedupes_by_message_id(self):
        u = self.parse([D(), A("m1", U(10, 20, 30, 5)), A("m1", U(10, 20, 30, 5)),
                        A("m1", U(10, 20, 30, 5))])
        self.assertEqual((u.turns, u.input, u.cache_read, u.cache_write, u.output),
                         (1, 10, 20, 30, 5))

    def test_missing_id_falls_back_to_uuid(self):
        rec = A("x", U(1, 0, 0, 1), uuid="u9")
        del rec["message"]["id"]
        u = self.parse([D(), rec, rec])
        self.assertEqual(u.turns, 1)

    def test_missing_usage_and_keys_are_zero(self):
        u = self.parse([D(), A("m1"), A("m2", {"output_tokens": 7})])
        self.assertEqual((u.turns, u.input, u.output), (2, 0, 7))

    def test_non_int_usage_values_count_as_zero(self):
        u = self.parse([D(), A("m1", {"input_tokens": "12", "output_tokens": 3,
                                      "cache_read_input_tokens": None,
                                      "cache_creation_input_tokens": 1.5})])
        self.assertEqual((u.turns, u.input, u.cache_read, u.cache_write, u.output),
                         (1, 0, 0, 0, 3))

    def test_zero_turn_file(self):
        u = self.parse([D()])
        self.assertEqual((u.turns, u.ctx_first, u.ctx_avg, u.ctx_peak), (0, 0, 0, 0))

    def test_truncated_last_line_counted(self):
        u = self.parse([D(), A("m1", U(1, 0, 0, 1))], raw_tail='{"type": "assis')
        self.assertEqual((u.turns, u.skipped_lines), (1, 1))

    def test_tool_chars_div_four(self):
        u = self.parse([D(), R(400), R(100, as_list=True)])
        self.assertEqual(u.tool_out, 125)

    def test_context_first_avg_peak(self):
        u = self.parse([D(), A("m1", U(10, 0, 0, 1)), A("m2", U(0, 100, 50, 1)),
                        A("m3", U(5, 5, 0, 1))])
        self.assertEqual((u.ctx_first, u.ctx_peak, u.ctx_avg), (10, 150, 56))

    def test_label_and_session(self):
        u = self.parse([D()])
        self.assertEqual((u.label, u.session, u.agent_id), ("developer", "s1", "a1"))

    def test_label_from_meta_strips_plugin_prefix(self):
        write_jsonl(self.path, [D(text="Ticket GH-1. Working tree: /home/x")])
        write_meta(self.path, "agent-sdlc-pipeline:architect-reviewer")
        self.assertEqual(usage.parse_file(self.path).label, "architect-reviewer")

    def test_label_from_meta_without_prefix(self):
        write_jsonl(self.path, [D(text="You are the developer agent.")])
        write_meta(self.path, "Explore")
        self.assertEqual(usage.parse_file(self.path).label, "Explore")

    def test_label_without_meta_unnamed_dispatch_is_agent(self):
        for text in ("Ticket GH-1. Working tree: /home/SENTINEL do it",
                     "# Fix the /home/SENTINEL bug", ""):
            with self.subTest(text=text):
                self.assertEqual(self.parse([D(text=text)]).label, "agent")

    def test_label_with_corrupt_meta_falls_back(self):
        write_jsonl(self.path, [D(text="Ticket GH-1. /home/SENTINEL")])
        self.path.with_name("agent-a1.meta.json").write_text("{not json")
        self.assertEqual(usage.parse_file(self.path).label, "agent")


if __name__ == "__main__":
    unittest.main()
