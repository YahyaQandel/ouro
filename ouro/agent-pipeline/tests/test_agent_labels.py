import unittest

from lib.agentpipeline import transcripts, usage
from tests.fixtures import Env, dispatch_line as D


class AgentLabels(unittest.TestCase):
    def setUp(self):
        self.env = Env(self)

    def load(self):
        d = next(self.env.cfg_dirs[0].glob("projects/*/s1/subagents"))
        return transcripts.load_agents(d)

    def test_meta_type_labels_agent_and_hides_dispatch_text(self):
        self.env.agent("s1", "a1", [D(text="Ticket GH-1. Working tree: /home/SENTINEL")],
                       agent_type="ouro:architect-reviewer")
        (a,) = self.load()
        self.assertEqual(a.role, "architect-reviewer")

    def test_unnamed_dispatch_without_meta_is_agent_not_prompt_text(self):
        self.env.agent("s1", "a1", [D(text="Ticket GH-1. /home/SENTINEL")])
        self.env.agent("s1", "a2", [D(text="# Fix the /home/SENTINEL bug",
                                      agent_id="a2", ts="2026-01-01T10:00:05Z")])
        self.assertEqual(sorted(a.role for a in self.load()),
                         ["agent", "agent #2"])

    def test_repeats_numbered(self):
        self.env.agent("s1", "a1", [D()], agent_type="ouro:developer")
        self.env.agent("s1", "a2", [D(agent_id="a2", ts="2026-01-01T10:00:05Z")],
                       agent_type="ouro:developer")
        self.assertEqual(sorted(a.role for a in self.load()),
                         ["developer", "developer #2"])

    def test_agents_and_usage_agree(self):
        p = self.env.agent("s1", "a1", [D(text="Ticket GH-1. /home/SENTINEL")],
                           agent_type="ouro:developer")
        self.assertEqual(self.load()[0].role, usage.parse_file(p).label)


if __name__ == "__main__":
    unittest.main()
