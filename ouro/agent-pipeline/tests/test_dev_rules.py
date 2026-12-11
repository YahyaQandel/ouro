"""The repo's root CLAUDE.md must keep the rules for developing on ouro."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

RULES = (
    "Co-Authored-By",
    "humanizer",
    "TDD",
    "Gherkin",
    "agents/automation-tester.md",
    "git worktree add",
    "status: in progress",
    "status: in review",
    "gh issue close",
    "test_command",
)


class DevRules(unittest.TestCase):
    def test_claude_md_states_every_rule(self):
        text = (ROOT / "CLAUDE.md").read_text()
        for rule in RULES:
            with self.subTest(rule=rule):
                self.assertIn(rule, text)


if __name__ == "__main__":
    unittest.main()
