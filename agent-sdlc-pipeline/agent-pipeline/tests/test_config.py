import tempfile
import tomllib
import unittest
from pathlib import Path

from lib.agentpipeline import config

ROOT = Path(__file__).resolve().parents[1]


def load_toml(text):
    d = tempfile.TemporaryDirectory()
    (Path(d.name) / "pipeline.toml").write_text(text)
    cfg = config.load(Path(d.name))
    d.cleanup()
    return cfg


class BudgetConfig(unittest.TestCase):
    def test_defaults(self):
        cfg = load_toml("[project]\nname='x'\n")
        self.assertEqual(cfg.developer_turns, 35)
        self.assertEqual(cfg.developer_continuations, 4)
        self.assertEqual(cfg.get("developer_turns"), "35")
        self.assertEqual(cfg.get("developer_continuations"), "4")

    def test_partial_section_keeps_other_default(self):
        cfg = load_toml("[project.budgets]\ndeveloper_turns = 20\n")
        self.assertEqual(cfg.developer_turns, 20)
        self.assertEqual(cfg.developer_continuations, 4)

    def test_zero_continuations_valid(self):
        cfg = load_toml("[project.budgets]\ndeveloper_continuations = 0\n")
        self.assertEqual(cfg.developer_continuations, 0)

    def test_minimum_turns_valid(self):
        self.assertEqual(
            load_toml("[project.budgets]\ndeveloper_turns = 5\n").developer_turns, 5)

    def test_invalid_turns(self):
        for bad in ("0", "4", "-1", "2.5", '"9"', "true"):
            with self.subTest(bad=bad):
                with self.assertRaises(config.ConfigError) as cm:
                    load_toml(f"[project.budgets]\ndeveloper_turns = {bad}\n")
                self.assertIn("developer_turns", str(cm.exception))

    def test_invalid_continuations(self):
        for bad in ("-1", "1.5", '"2"', "false"):
            with self.subTest(bad=bad):
                with self.assertRaises(config.ConfigError):
                    load_toml(f"[project.budgets]\ndeveloper_continuations = {bad}\n")

    def test_non_table_budgets_raise_config_error(self):
        for text in ("[project]\nbudgets = 5\n", '[project]\nbudgets = "x"\n'):
            with self.subTest(text=text):
                with self.assertRaises(config.ConfigError) as cm:
                    load_toml(text)
                self.assertIn("[project.budgets]", str(cm.exception))

    def test_found_walking_up(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "pipeline.toml").write_text(
                "[project.budgets]\ndeveloper_turns = 12\n")
            sub = Path(d) / "a" / "b"
            sub.mkdir(parents=True)
            self.assertEqual(config.load(sub).developer_turns, 12)

    def test_example_tomls_parse_and_document_budgets(self):
        for p in (ROOT / "pipeline.example.toml",
                  ROOT.parent / "pipeline.example.toml"):
            with self.subTest(p=str(p)):
                text = p.read_text()
                tomllib.loads(text)
                self.assertIn("developer_turns", text)
                self.assertIn("developer_continuations", text)


if __name__ == "__main__":
    unittest.main()
