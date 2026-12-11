import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from lib.agentpipeline import config, locate, runs, tasks


def git(*args, cwd):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


@unittest.skipUnless(shutil.which("git"), "git not installed")
class SaveRun(unittest.TestCase):
    def setUp(self):
        locate.repo_paths.cache_clear()
        self.addCleanup(locate.repo_paths.cache_clear)
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.main = self.tmp / "main"
        self.main.mkdir()
        git("init", "-q", cwd=self.main)
        (self.main / "pipeline.toml").write_text(
            '[project]\ntask_pattern = "GH-\\\\d+"\n')
        git("add", ".", cwd=self.main)
        git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q",
            "-m", "init", cwd=self.main)
        self.wt = self.tmp / "wt"
        git("worktree", "add", "-q", str(self.wt), cwd=self.main)
        run = self.wt / ".scratch" / "GH-9-thing"
        (run / "agent-logs").mkdir(parents=True)
        (run / "pipeline-status.md").write_text("# status\n")
        (run / "agent-logs" / "03-developer.md").write_text("log\n")
        (self.wt / ".scratch" / "other").mkdir()
        (self.wt / ".scratch" / "other" / "x.md").write_text("x\n")

    def test_copies_run_to_main_checkout(self):
        cfg = config.load(self.wt)
        saved = runs.save(cfg, "GH-9-thing")
        dst = self.main / ".scratch" / "GH-9-thing"
        self.assertEqual(saved, [dst])
        self.assertEqual((dst / "pipeline-status.md").read_text(), "# status\n")
        self.assertTrue((dst / "agent-logs" / "03-developer.md").is_file())
        self.assertFalse((self.main / ".scratch" / "other").exists())

    def test_survives_worktree_removal_and_tasks_work_from_main(self):
        runs.save(config.load(self.wt), "GH-9-thing")
        git("worktree", "remove", "--force", str(self.wt), cwd=self.main)
        cfg = config.load(self.main)
        self.assertEqual([r.name for r in runs.runs(cfg)], ["GH-9-thing"])
        self.assertIn("GH-9", [t.key for t in tasks.index(cfg)])

    def test_without_slug_saves_every_run_and_is_idempotent(self):
        cfg = config.load(self.wt)
        self.assertEqual(len(runs.save(cfg)), 2)
        (self.wt / ".scratch" / "GH-9-thing" / "spec.md").write_text("s\n")
        runs.save(cfg)
        self.assertTrue(
            (self.main / ".scratch" / "GH-9-thing" / "spec.md").is_file())

    def test_noop_in_main_checkout(self):
        self.assertEqual(runs.save(config.load(self.main)), [])

    def test_unknown_slug_saves_nothing(self):
        self.assertEqual(runs.save(config.load(self.wt), "nope"), [])


if __name__ == "__main__":
    unittest.main()
