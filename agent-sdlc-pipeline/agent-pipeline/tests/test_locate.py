import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from lib.agentpipeline import config, locate
from tests.fixtures import assistant_line as A, dispatch_line as D, write_jsonl


def slug(p: Path) -> str:
    return str(p).replace("/", "-").replace(".", "-")


def git(*args, cwd):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


@unittest.skipUnless(shutil.which("git"), "git not installed")
class WorktreeLookup(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.main = self.tmp / "main"
        self.main.mkdir()
        git("init", "-q", cwd=self.main)
        git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q",
            "--allow-empty", "-m", "init", cwd=self.main)
        self.wt = self.tmp / "wt"
        git("worktree", "add", "-q", str(self.wt), cwd=self.main)
        self.cfgdir = self.tmp / "cfg"
        (self.cfgdir / "projects").mkdir(parents=True)
        for root in (self.main, self.wt):
            (root / "pipeline.toml").write_text(
                f'[transcripts]\nsearch = ["{self.cfgdir}"]\n')
        home = self.tmp / "home"
        home.mkdir()
        for p in (mock.patch("pathlib.Path.home", return_value=home),
                  mock.patch.dict(os.environ, {}, clear=False)):
            p.start()
            self.addCleanup(p.stop)
        os.environ.pop("CLAUDE_CONFIG_DIR", None)

    def seed(self, root, session):
        write_jsonl(self.cfgdir / "projects" / slug(root) / session / "subagents"
                    / "agent-a.jsonl", [D(), A("m1")])

    def test_worktree_finds_sessions_of_main_checkout(self):
        self.seed(self.main, "s-main")
        cfg = config.load(self.wt)
        names = [s.parent.name for s in locate.session_dirs(cfg)]
        self.assertEqual(names, ["s-main"])
        self.assertEqual(locate.resolve_session(cfg, "s-ma").parent.name, "s-main")

    def test_worktree_merges_own_and_main_sessions(self):
        self.seed(self.main, "s-main")
        self.seed(self.wt, "s-wt")
        cfg = config.load(self.wt)
        self.assertEqual(sorted(s.parent.name for s in locate.session_dirs(cfg)),
                         ["s-main", "s-wt"])

    def test_main_checkout_not_listed_twice(self):
        self.seed(self.main, "s-main")
        cfg = config.load(self.main)
        self.assertEqual(len(locate.project_dirs(cfg)), 1)

    def test_outside_git_is_silent(self):
        plain = self.tmp / "plain"
        plain.mkdir()
        (plain / "pipeline.toml").write_text(
            f'[transcripts]\nsearch = ["{self.cfgdir}"]\n')
        with mock.patch.dict(os.environ, {"GIT_CEILING_DIRECTORIES": str(self.tmp)}):
            cfg = config.load(plain)
            self.assertEqual(locate.session_dirs(cfg), [])


if __name__ == "__main__":
    unittest.main()
