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

    def test_automation_tester_uses_automation_review_skill(self):
        skill_dir = PLUGIN / "skills" / "automation-review"
        skill = (skill_dir / "SKILL.md").read_text()
        self.assertIn("name: automation-review", skill)
        self.assertNotIn("disable-model-invocation", skill)
        self.assertFalse((skill_dir / "standards.md").exists())
        agent = (PLUGIN / "agents" / "automation-tester.md").read_text()
        tools = agent[agent.index("tools:"):].split("\n", 1)[0]
        self.assertIn("Skill", tools)
        self.assertIn("`automation-review` skill", agent)
        self.assertIn("skills/automation-review/SKILL.md", agent)
        self.assertNotIn("standards.md", agent)
        self.assertNotIn("Self-Check Before Finalizing", agent)

    def test_automation_tester_follows_existing_e2e_style(self):
        agent = (PLUGIN / "agents" / "automation-tester.md").read_text()
        detect = agent[agent.index("### 2. Detect the Existing Test Style"):]
        detect = " ".join(detect[:detect.index("\n### ", 5)].split())
        for text in (".feature", "@cucumber/cucumber", "playwright-bdd",
                     "test.describe", "*.spec.ts", "more files",
                     "no E2E suite"):
            with self.subTest(text=text):
                self.assertIn(text, detect)
        for text in ("Gherkin style", "describe/it style", "npx bddgen",
                     "**Test style**:"):
            with self.subTest(text=text):
                self.assertIn(text, agent)
        self.assertNotIn("Gherkin describes behavior.**", agent)

    def test_orchestrator_runs_bddgen_only_for_playwright_bdd(self):
        orch = (PLUGIN / "agents" / "orchestrator.md").read_text()
        step6 = orch[orch.index("### Step 6"):]
        step6 = " ".join(step6[:step6.index("\n### ", 5)].split())
        self.assertIn("npx bddgen", step6)
        self.assertIn("only when the project uses playwright-bdd", step6)
        step5 = orch[orch.index("### Step 5"):]
        step5 = step5[:step5.index("\n### ", 5)]
        self.assertIn("in the project's existing test style", step5)

    def test_review_skill_has_only_the_short_sections(self):
        skill = (PLUGIN / "skills" / "automation-review" / "SKILL.md").read_text()
        headings = [l[3:] for l in skill.splitlines() if l.startswith("## ")]
        self.assertEqual(headings, ["Core Principles", "Design Patterns",
                                    "Selector Strategy", "Anti-Patterns",
                                    "Integration with Other Agents"])
        patterns = skill[skill.index("## Design Patterns"):skill.index("## Selector")]
        for name in ("Page Object Model", "Encapsulation", "Inheritance",
                     "Abstraction", "Factory", "Strategy", "Singleton",
                     "Single responsibility", "Open/closed",
                     "Interface segregation", "Dependency inversion"):
            with self.subTest(pattern=name):
                self.assertIn(name, patterns)
        self.assertIn("without Liskov", patterns)
        self.assertLess(len(skill.splitlines()), 100)
        self.assertIn("Use this section only inside Ouro", skill)

    def test_selector_priority_matches_between_agent_and_skill(self):
        agent = (PLUGIN / "agents" / "automation-tester.md").read_text()
        skill = (PLUGIN / "skills" / "automation-review" / "SKILL.md").read_text()
        order = ["data-testid", "stable `id`", "getByRole", "getByLabel"]
        for name, text in (("agent", agent), ("skill", skill)):
            section = text[text.index("## Selector"):]
            section = section[:section.index("\n## ", 5)]
            with self.subTest(doc=name):
                pos = [section.index(s) for s in order]
                self.assertEqual(pos, sorted(pos))
                self.assertIn("auto-generated", section)
                self.assertIn("no source access", section)


if __name__ == "__main__":
    unittest.main()
