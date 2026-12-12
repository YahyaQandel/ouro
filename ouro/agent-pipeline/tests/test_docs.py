"""Agent and skill docs must agree on the commands they tell agents to run."""
import unittest
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[2]
USAGE_CMD = "ouro usage --json --task <KEY>"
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
        self.assertIn("ouro usage", section)

    def test_readme_lists_output_column_and_flag_positions(self):
        readme = " ".join((PLUGIN / "agent-pipeline" / "README.md").read_text().split())
        self.assertNotIn("Every command takes `--task", readme)
        self.assertIn("tool output, output tokens, total tokens", readme)

    def test_orchestrator_resolves_ouro_before_first_use(self):
        orch = (PLUGIN / "agents" / "orchestrator.md").read_text()
        step0 = orch[orch.index("### Step 0"):orch.index("### Step 1a")]
        flat = " ".join(step0.split())
        for needle in ("command -v ouro", "${CLAUDE_PLUGIN_ROOT}/agent-pipeline/bin/ouro",
                       "**ouro**:", "stop"):
            with self.subTest(needle=needle):
                self.assertIn(needle, flat)
        # resolution comes before the first `ouro config` call
        self.assertLess(orch.index("command -v ouro"), orch.index("ouro config --get"))

    def test_orchestrator_calls_use_resolved_path(self):
        orch = " ".join((PLUGIN / "agents" / "orchestrator.md").read_text().split())
        self.assertIn("recorded in `pipeline-status.md`", orch)

    def test_root_readme_install_mentions_ouro_command(self):
        readme = " ".join((PLUGIN.parent / "README.md").read_text().split())
        install = readme[readme.index("## Install"):readme.index("## Per-project setup")]
        self.assertIn("ouro", install)
        self.assertIn("PATH", install)

    def test_readme_shows_live_architecture_gif(self):
        gif = "docs/assets/ouro-live.gif"
        readme = (PLUGIN.parent / "README.md").read_text()
        whats_inside = readme[readme.index("## What's inside"):]
        whats_inside = whats_inside[:whats_inside.index("\n## ", 5)]
        self.assertIn(gif, whats_inside)
        self.assertTrue((PLUGIN.parent / gif).is_file())

    def test_orchestrator_step0_starts_dashboard_after_worktree(self):
        orch = (PLUGIN / "agents" / "orchestrator.md").read_text()
        step0 = orch[orch.index("### Step 0"):orch.index("### Step 1a")]
        flat = " ".join(step0.split())
        self.assertIn("web --background", flat)
        self.assertLess(step0.index("git worktree add"),
                        step0.index("web --background"))
        self.assertIn("never a blocker", flat)
        self.assertIn("next free port", flat)
        self.assertIn("printed URL", flat)

    def test_readmes_say_dashboard_starts_on_its_own(self):
        for path in (PLUGIN.parent / "README.md", PLUGIN / "agent-pipeline" / "README.md"):
            flat = " ".join(path.read_text().split())
            with self.subTest(readme=str(path)):
                self.assertIn("starts on its own", flat)
                self.assertIn("web --background", flat)
                self.assertIn("?task=", flat)
                self.assertIn("next free port", flat)
                self.assertIn("printed URL", flat)
                self.assertIn("/api/ping", flat)


if __name__ == "__main__":
    unittest.main()
