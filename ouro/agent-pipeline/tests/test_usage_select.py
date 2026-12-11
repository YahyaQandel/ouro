import dataclasses
import unittest

from lib.agentpipeline import usage
from tests.fixtures import (Env, assistant_line as A, dispatch_line as D,
                            usage_of as U)


def dev(n, ts, agent_id):
    return [D(agent_id=agent_id, ts=ts),
            A("m%s" % agent_id, U(n, 0, 0, 1), ts=ts)]


class Select(unittest.TestCase):
    def test_same_agent_in_two_config_dirs_counted_once(self):
        env = Env(self)
        recs = dev(10, "2026-01-01T10:00:00Z", "a1")
        env.agent("s1", "a1", recs, cfg_index=0)
        env.agent("s1", "a1", recs, cfg_index=1)
        rep = usage.collect(usage.select(env.cfg, None, "GH-25"))
        self.assertEqual(len(rep.agents), 1)
        self.assertEqual(rep.totals["turns"], 1)

    def test_continuations_get_numbered_labels_in_start_order(self):
        env = Env(self)
        env.agent("s1", "b", dev(1, "2026-01-01T11:00:00Z", "b"))
        env.agent("s1", "a", dev(2, "2026-01-01T10:00:00Z", "a"))
        env.agent("s1", "c", dev(3, "2026-01-01T12:00:00Z", "c"))
        rep = usage.collect(usage.select(env.cfg, None, "GH-25"))
        self.assertEqual([a.label for a in rep.agents],
                         ["developer", "developer #2", "developer #3"])
        self.assertEqual([a.input for a in rep.agents], [2, 1, 3])

    def test_totals_equal_sum_of_rows(self):
        env = Env(self)
        env.agent("s1", "a", dev(7, "2026-01-01T10:00:00Z", "a"))
        env.agent("s2", "b", dev(5, "2026-01-02T10:00:00Z", "b"))
        rep = usage.collect(usage.select(env.cfg, None, "GH-25"))
        self.assertEqual(rep.totals["input"], 12)
        self.assertEqual(rep.totals["turns"], 2)
        self.assertEqual(rep.totals["total_tokens"],
                         sum(a.total_tokens for a in rep.agents))

    def test_unknown_session_exits(self):
        env = Env(self)
        env.agent("s1", "a", dev(1, "2026-01-01T10:00:00Z", "a"))
        with self.assertRaises(usage.UsageError) as cm:
            usage.select(env.cfg, "zzz", None)
        self.assertIn("No session matching 'zzz'", str(cm.exception))
        self.assertIn("Searched:", str(cm.exception))

    def test_unknown_task_exits(self):
        env = Env(self)
        env.agent("s1", "a", dev(1, "2026-01-01T10:00:00Z", "a"))
        with self.assertRaises(usage.UsageError) as cm:
            usage.select(env.cfg, None, "GH-999")
        self.assertIn("GH-999", str(cm.exception))

    def test_task_without_sessions_exits_naming_task(self):
        env = Env(self)
        (env.root / ".scratch" / "GH-7-thing").mkdir(parents=True)
        with self.assertRaises(usage.UsageError) as cm:
            usage.select(env.cfg, None, "GH-7")
        self.assertIn("GH-7", str(cm.exception))

    def test_session_wins_over_task(self):
        env = Env(self)
        env.agent("s1", "a", dev(1, "2026-01-01T10:00:00Z", "a"))
        sel = usage.select(env.cfg, "s1", "GH-999")
        self.assertIsNone(sel.key)


class Immutability(unittest.TestCase):
    def _report(self):
        env = Env(self)
        env.agent("s1", "a", dev(5, "2026-01-01T10:00:00Z", "a1"))
        env.agent("s1", "b", dev(7, "2026-01-01T11:00:00Z", "a2"))
        return usage.collect(usage.select(env.cfg, None, "GH-25"))

    def test_agent_usage_and_report_frozen(self):
        rep = self._report()
        with self.assertRaises(dataclasses.FrozenInstanceError):
            rep.agents[0].label = "x"
        with self.assertRaises(dataclasses.FrozenInstanceError):
            rep.key = "x"

    def test_totals_and_most_expensive_derived(self):
        rep = self._report()
        self.assertNotIn("totals", {f.name for f in dataclasses.fields(rep)})
        self.assertEqual(rep.totals["input"], 12)
        self.assertEqual(rep.most_expensive, rep.agents[1])
        self.assertEqual(rep.totals["most_expensive"]["label"],
                         rep.agents[1].label)

    def test_totals_empty_report(self):
        rep = usage.Report(None, [], [])
        self.assertEqual(rep.totals["turns"], 0)
        self.assertIsNone(rep.most_expensive)
        self.assertIsNone(rep.totals["most_expensive"])


if __name__ == "__main__":
    unittest.main()
