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


class SharedSlug(unittest.TestCase):
    def test_one_slug_function(self):
        self.assertFalse(hasattr(locate, "_slug"))
        self.assertEqual(config.project_slug(Path("/a/b.c")), "-a-b-c")


def git(*args, cwd):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


@unittest.skipUnless(shutil.which("git"), "git not installed")
class WorktreeLookup(unittest.TestCase):
    def setUp(self):
        locate.repo_paths.cache_clear()
        self.addCleanup(locate.repo_paths.cache_clear)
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

    def test_failed_git_call_is_retried(self):
        real = subprocess.run
        calls = []

        def flaky(*a, **k):
            calls.append(a)
            if len(calls) == 1:
                raise subprocess.TimeoutExpired("git", 5)
            return real(*a, **k)

        with mock.patch.object(locate.subprocess, "run", flaky):
            self.assertIsNone(locate.repo_paths(self.wt))
            self.assertEqual(locate.repo_paths(self.wt), (self.wt, self.main))
            self.assertEqual(len(calls), 2)
            locate.repo_paths(self.wt)
            self.assertEqual(len(calls), 2)  # success is cached

    def test_nonzero_git_exit_is_retried(self):
        bad = subprocess.CompletedProcess([], 129, "", "bad option")
        with mock.patch.object(locate.subprocess, "run", return_value=bad):
            self.assertIsNone(locate.repo_paths(self.wt))
        self.assertEqual(locate.repo_paths(self.wt), (self.wt, self.main))

    def test_no_dead_main_worktree(self):
        self.assertFalse(hasattr(locate, "main_worktree"))

    def nested(self, root):
        sub = root / "sub"
        sub.mkdir(exist_ok=True)
        (sub / "pipeline.toml").write_text(
            f'[transcripts]\nsearch = ["{self.cfgdir}"]\n')
        return config.load(sub)

    def test_nested_project_in_main_checkout_has_one_slug(self):
        self.assertEqual(locate.slugs(self.nested(self.main)),
                         [slug(self.main / "sub")])

    def test_nested_project_in_worktree_maps_to_main_subfolder(self):
        self.assertEqual(locate.slugs(self.nested(self.wt)),
                         [slug(self.wt / "sub"), slug(self.main / "sub")])

    def test_repo_lookup_is_cached_per_root(self):
        cfg = config.load(self.wt)
        real = subprocess.run
        with mock.patch("subprocess.run", side_effect=real) as run:
            locate.slugs(cfg)
            locate.slugs(cfg)
        self.assertEqual(run.call_count, 1)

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
