"""Regression tests for the orchestrator's finished-worktree cleanup and worker launch command.

    python3 instructions/orchestrator/test_orch_worktree.py

Each case builds a throwaway origin, main checkout, and worktree under a temporary directory.
Nothing touches the real repository, cmux, or the network.
"""

import importlib.util
import os
import pathlib
import stat
import subprocess
import tempfile
import unittest
from types import SimpleNamespace

HERE = pathlib.Path(__file__).resolve().parent
SCRIPTS = HERE.parent.parent / "skills" / "cng-orchestrate" / "scripts"
spec = importlib.util.spec_from_file_location("orch", SCRIPTS / "orch.py")
orch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(orch)
REAL = {k: getattr(orch, k) for k in ("cmux", "workspaces", "process_cwds")}


def git(*args, cwd):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)


class RemoveFinishedWorktree(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = pathlib.Path(self.tmp.name).resolve()
        self.origin, self.main = root / "origin.git", root / "main"
        git("init", "-q", "--bare", "-b", "main", str(self.origin), cwd=root)
        git("clone", "-q", str(self.origin), str(self.main), cwd=root)
        for k, v in (("user.email", "t@example.com"), ("user.name", "t"), ("commit.gpgsign", "false")):
            git("config", k, v, cwd=self.main)
        (self.main / "a.txt").write_text("a\n")
        git("add", "a.txt", cwd=self.main)
        git("commit", "-q", "-m", "init", cwd=self.main)
        git("push", "-q", "origin", "HEAD:main", cwd=self.main)
        git("fetch", "-q", cwd=self.main)
        self.wt = root / "wt"
        git("worktree", "add", "-q", "--track", "-b", "feature", str(self.wt), "origin/main", cwd=self.main)
        (root / "logs").mkdir()
        orch.CFG = {"main_checkout": str(self.main)}
        orch.DIR = root
        orch.DRY = False

    def tearDown(self):
        for k, v in REAL.items():
            setattr(orch, k, v)
        self.tmp.cleanup()

    def test_a_new_worktree_gets_no_env_file_unless_the_config_lists_it(self):
        (self.main / ".env").write_text("SECRET=1\n")
        root = pathlib.Path(self.tmp.name).resolve()
        it = {"n": 7, "worktree": str(root / "wt7"), "branch": "x/issue-7/seven"}
        orch.ensure_worktree(it)
        self.assertFalse((root / "wt7" / ".env").exists(), "copy_files is empty by default")
        orch.CFG["copy_files"] = [".env"]
        it8 = {"n": 8, "worktree": str(root / "wt8"), "branch": "x/issue-8/eight"}
        orch.ensure_worktree(it8)
        self.assertEqual((root / "wt8" / ".env").read_text(), "SECRET=1\n")

    def test_a_checkout_is_readable_by_others_and_a_copied_file_by_its_owner_only(self):
        root = pathlib.Path(self.tmp.name).resolve()
        (self.main / ".env").write_text("SECRET=1\n")
        (self.main / ".env").chmod(0o600)
        (self.main / "local.cfg").write_text("x\n")
        (self.main / "local.cfg").chmod(0o644)
        orch.CFG["copy_files"] = [".env", "local.cfg"]

        def mode(p):
            return stat.S_IMODE(p.stat().st_mode)

        for umask, n in ((0o022, 9), (0o077, 10)):
            with self.subTest(umask=oct(umask)):
                old = os.umask(umask)
                try:
                    orch.ensure_worktree({"n": n, "worktree": str(root / f"wt{n}"), "branch": f"x/issue-{n}/w"})
                    self.assertEqual(os.umask(umask), umask, "the process's own umask is back after the checkout")
                finally:
                    os.umask(old)
                wt = root / f"wt{n}"
                self.assertEqual(mode(wt / "a.txt"), 0o644, "a build that runs as another user reads tracked files")
                self.assertEqual((mode(wt / ".env"), mode(wt / "local.cfg")), (0o600, 0o600))

    def test_clean_pushed_branch_is_removed(self):
        self.assertIn("worktree removed", orch.remove_clean_worktree(str(self.wt)))
        self.assertFalse(self.wt.exists())

    def test_untracked_file_kept_even_when_git_hides_untracked(self):
        git("config", "status.showUntrackedFiles", "no", cwd=self.main)
        (self.wt / "new.py").write_text("x\n")
        self.assertIn("kept", orch.remove_clean_worktree(str(self.wt)))
        self.assertTrue((self.wt / "new.py").exists())

    def test_unpushed_commit_kept(self):
        git("commit", "-q", "--allow-empty", "-m", "local", cwd=self.wt)
        self.assertIn("unpushed", orch.remove_clean_worktree(str(self.wt)))
        self.assertTrue(self.wt.exists())

    def test_detached_head_kept(self):
        git("checkout", "-q", "--detach", cwd=self.wt)
        git("commit", "-q", "--allow-empty", "-m", "detached", cwd=self.wt)
        self.assertIn("detached HEAD", orch.remove_clean_worktree(str(self.wt)))
        self.assertTrue(self.wt.exists())

    def test_process_running_inside_kept(self):
        proc = subprocess.Popen(["sleep", "30"], cwd=self.wt)
        try:
            self.assertIn("process is still running", orch.remove_clean_worktree(str(self.wt)))
            self.assertTrue(self.wt.exists())
        finally:
            proc.kill()
            proc.wait()

    def test_process_scan_failure_keeps_worktree(self):
        orch.process_cwds = lambda: (False, [])
        self.assertIn("couldn't check for running processes", orch.remove_clean_worktree(str(self.wt)))
        self.assertTrue(self.wt.exists())

    def test_partial_process_scan_keeps_worktree(self):
        self.addCleanup(setattr, orch.platform_probe, "SYSTEM", orch.platform_probe.SYSTEM)
        orch.platform_probe.SYSTEM = "Darwin"  # lsof is the macOS scan; Linux reads /proc
        partial = SimpleNamespace(returncode=1, stdout="p1\nn/somewhere/else\n", stderr="lsof: skipped")
        real_run = orch.subprocess.run
        orch.subprocess.run = lambda cmd, *a, **k: partial if cmd[0] == "lsof" else real_run(cmd, *a, **k)
        try:
            self.assertIn("couldn't check for running processes", orch.remove_clean_worktree(str(self.wt)))
        finally:
            orch.subprocess.run = real_run
        self.assertTrue(self.wt.exists())

    def test_failed_workspace_close_stays_active_and_retries(self):
        uuid = "11111111-2222-3333-4444-555555555555"
        calls = []

        def failing(*a, **k):
            calls.append(a)
            return SimpleNamespace(returncode=1, stdout="", stderr="close failed")

        orch.cmux = failing
        orch.workspaces = lambda: {uuid: {"ref": "workspace:1", "name": "#1 x"}}
        rt = {"status": "active", "ws_uuid": uuid, "worktree": str(self.wt)}
        for _ in range(2):
            line = orch.close_worker(1, rt, "ticket closed")
            self.assertIn("didn't close", line)
            self.assertEqual(rt["status"], "active")
            self.assertTrue(self.wt.exists())
        self.assertEqual(len(calls), 2)
        orch.cmux = lambda *a, **k: SimpleNamespace(returncode=0, stdout="", stderr="")
        orch.workspaces = lambda: {}
        self.assertIn("worktree removed", orch.close_worker(1, rt, "ticket closed"))
        self.assertEqual(rt["status"], "done")
        self.assertFalse(self.wt.exists())


class LaunchCommand(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        orch.DIR = pathlib.Path(self.tmp.name)
        self.it = {"n": 7, "worktree": "/tmp/wt"}
        self.rt = {"session": "11111111-2222-3333-4444-555555555555"}

    def tearDown(self):
        self.tmp.cleanup()

    def test_restart_resumes_without_name_and_keeps_the_model(self):
        orch.CFG = {}
        first = orch.copilot_cmd(self.it, self.rt, first=True)
        again = orch.copilot_cmd(self.it, self.rt, first=False)
        self.assertIn("--name issue-7", first)
        self.assertNotIn("--name", again)
        for cmd in (first, again):
            self.assertIn("--model claude-opus-5.5 --reasoning-effort xhigh", cmd)

    def test_configured_model_and_effort_are_used(self):
        orch.CFG = {"worker_model": "gpt-6.1-sol", "worker_reasoning_effort": "high"}
        self.assertIn("--model gpt-6.1-sol --reasoning-effort high", orch.copilot_cmd(self.it, self.rt, first=False))


if __name__ == "__main__":
    unittest.main()
