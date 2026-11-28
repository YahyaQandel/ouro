"""Agent and skill docs must agree on the commands they tell agents to run."""
import unittest
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[2]
USAGE_CMD = "pipeline usage --json --task <KEY>"
DIFF_CMD = "git diff --shortstat $(git merge-base HEAD <default-branch>)"


class Docs(unittest.TestCase):
    def test_step8_matches_reflection_skill(self):
        skill = (PLUGIN / "skills" / "reflection" / "SKILL.md").read_text()
        orch = (PLUGIN / "agents" / "orchestrator.md").read_text()
        step8 = orch[orch.index("### Step 8"):]
        step8 = step8[:step8.index("\n### ", 5)]
        for cmd in (USAGE_CMD, DIFF_CMD):
            with self.subTest(cmd=cmd):
                self.assertIn(cmd, " ".join(skill.split()))
                self.assertIn(cmd, " ".join(step8.split()))
        self.assertIn("worktree", step8)
        self.assertIn("Before invoking the reflection skill", step8)
        self.assertNotIn("Before it,", step8)

    def test_completed_continuation_report_covers_every_part(self):
        phrase = "covering every part"
        merged = "merged from the earlier `dev-progress.md` files"
        dev = (PLUGIN / "agents" / "developer.md").read_text()
        section = dev[dev.index("\n### Turn Budget and PARTIAL") + 1:]
        section = " ".join(section[:section.index("\n### ", 5)].split())
        orch = (PLUGIN / "agents" / "orchestrator.md").read_text()
        step3 = orch[orch.index("### Step 3"):]
        step3 = " ".join(step3[:step3.index("\n### ", 5)].split())
        for name, text in (("developer", section), ("orchestrator", step3)):
            with self.subTest(doc=name):
                self.assertIn(phrase, text)
                self.assertIn(merged, text)

    def test_developer_budget_unit_is_not_turns_column(self):
        dev = (PLUGIN / "agents" / "developer.md").read_text()
        section = dev[dev.index("\n### Turn Budget and PARTIAL") + 1:]
        section = " ".join(section[:section.index("\n### ", 5)].split())
        self.assertIn("not the TURNS column", section)
        self.assertIn("pipeline usage", section)

    def test_readme_lists_output_column_and_flag_positions(self):
        readme = " ".join((PLUGIN / "agent-pipeline" / "README.md").read_text().split())
        self.assertNotIn("Every command takes `--task", readme)
        self.assertIn("tool output, output tokens, total tokens", readme)


if __name__ == "__main__":
    unittest.main()
