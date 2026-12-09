"""Unit tests for the eval runner: command stand-ins, stream parsing, workspace setup."""
import importlib.util
import json
import os
import pathlib
import re
import sys
import tempfile
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parent.parent


def load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


shim = load("shim", "scripts/evals/shim.py")
run = load("run", "scripts/evals/run.py")
leak_scan = load("leak_scan", "scripts/leak_scan.py")


class Shim(unittest.TestCase):
    RESPONSES = [{"args": ["auth", "status"]}, {"args_regex": ["issue", "create", ".*"]}]

    def test_exact_and_positional_regex_matching(self):
        self.assertEqual(shim.match(self.RESPONSES, ["auth", "status"])[0], 0)
        self.assertEqual(shim.match(self.RESPONSES, ["issue", "create", "--title=x"])[0], 1)

    def test_argument_count_must_match_and_misses_return_minus_one(self):
        self.assertEqual(shim.match(self.RESPONSES, ["issue", "create", "a", "b"])[0], -1)
        self.assertEqual(shim.match(self.RESPONSES, ["auth", "token"])[0], -1)

    def test_object_stdout_is_json(self):
        self.assertEqual(json.loads(shim.render_stdout({"stdout": {"a": 1}}, ROOT)), {"a": 1})

class Sanitize(unittest.TestCase):
    def test_machine_local_ids_are_replaced(self):
        home = "/" + "Users" + "/someone"
        # Assembled at runtime, so the leak scan doesn't flag this file.
        state, shims, tmp = "session-" + "state", "cmux-cli-" + "shims", "/private/" + "tmp/claude-"
        raw = (f"{home}/.copilot/{state}/58cc475b-435b-4704-9a1b-0123456789ab/files/a.md "
               "/private/var/" + "folders/qp/" + "a1b2c3d4e5f6g7h8i9j_0klmnopqrst/T/tmp.x/f1.md "
               f"{tmp}501/-private-var-folders-qp-abc/scratch "
               f"{home}/.cmuxterm/{shims}/A1FDC6E8-7BE0-47FB-8371-49532D817083/claude")
        out = run.sanitize(raw, {})
        self.assertEqual(out, "~/.copilot/session-state/<session>/files/a.md <tmp>/T/tmp.x/f1.md "
                              "<claude-tmp>/scratch ~/.cmuxterm/cmux-cli-shims/<id>/claude")

    def test_nothing_the_leak_scan_flags_survives_and_the_json_still_parses(self):
        # Assembled at runtime, so the leak scan doesn't flag this file; the machine id is made up.
        uuid = "58cc475b-435b-4704-9a1b-0123456789ab"
        state, shims, tmp = "session-" + "state", "cmux-cli-" + "shims", "/private/" + "tmp/claude-"
        slug = "-private-var-" + "folders-qp-" + "a1b2c3d4e5f6g7h8i9j-0klmnopqrst-T-cng-eval-x-ws"
        texts = [f"~/.copilot/{state}/421fd57e-\u2026/files/orch/",  # agents shorten ids in prose
                 f"~/{shims}/A1FDC6E8-\u2026",
                 f"{tmp}501/{slug}/{uuid}/scratchpad/plan.md",  # Claude Code's temp folder and session id
                 f"~/.claude/projects/{slug}/{uuid}/tool-results/b.txt",
                 "~/.claude/projects/-" + "Users-someone-work-app/x.jsonl",  # the start directory names the user
                 f'cat "{tmp}501/scratch"',
                 f"ls {tmp}501/x\nnext line"]
        patterns = [(n, re.compile(p)) for n, p in leak_scan.GENERIC.items()]
        for text in texts:
            with self.subTest(text=text):
                dumped = json.dumps([text])  # results are sanitized as JSON text, with escaped quotes and newlines
                self.assertTrue(leak_scan.scan_text("in", dumped, patterns, []))
                out = run.sanitize(dumped, {})
                self.assertEqual(leak_scan.scan_text("out", out, patterns, []), [])
                self.assertEqual(len(json.loads(out)), 1)
        self.assertEqual(run.sanitize(json.dumps([texts[3], texts[4], texts[6]]), {}),
                         json.dumps(["~/.claude/projects/<project>/<session>/tool-results/b.txt",
                                     "~/.claude/projects/<project>/x.jsonl", "ls <claude-tmp>\nnext line"]))

    def test_a_regrade_hides_the_workspace_root_the_run_used(self):
        with tempfile.TemporaryDirectory() as d:
            trial = pathlib.Path(d) / "some-task" / "trial-1"
            trial.mkdir(parents=True)
            (trial / "trial.json").write_text(json.dumps({"workspace_at_run": "/tmp/cng-eval-abc/some-task/trial-1/ws"}))
            self.assertEqual(run.workspace_roots(pathlib.Path(d)), {"/tmp/cng-eval-abc": "<workspace-root>"})


class HarnessBinary(unittest.TestCase):
    def test_a_terminal_wrapper_that_calls_the_harness_again_is_skipped(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            shim, real = root / ".cmuxterm" / "cmux-cli-shims" / "ABC", root / "bin"
            for folder in (shim, real):
                folder.mkdir(parents=True)
                (folder / "claude").write_text("#!/bin/sh\n")
                (folder / "claude").chmod(0o755)
            found = run.resolve_binary("claude", path=f"{shim}:{real}")
            self.assertEqual(pathlib.Path(found), real / "claude")


class StreamParsing(unittest.TestCase):
    def test_claude_stream_maps_tools_and_records_the_slash_skill(self):
        lines = [json.dumps(e) for e in [
            {"type": "system", "subtype": "init", "session_id": "s1", "slash_commands": ["cng-x"]},
            {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "t1", "name": "Bash", "input": {"command": "make verify"}},
                                                          {"type": "tool_use", "id": "t2", "name": "Write", "input": {"file_path": "/w/a.py", "content": "x"}}]}},
            {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "t1", "is_error": True}]}},
            {"type": "result", "result": "done", "num_turns": 2, "total_cost_usd": 0.5, "usage": {"input_tokens": 3, "output_tokens": 4}},
        ]]
        p = run.parse_claude_stream(lines, "cng-x", True)
        self.assertEqual([(c["name"], c["success"]) for c in p["tool_calls"]], [("bash", False), ("create", True)])
        self.assertEqual(p["tool_calls"][1]["arguments"]["path"], "/w/a.py")
        self.assertEqual(p["skill_invocations"], [{"name": "cng-x"}])
        self.assertEqual((p["final_output"], p["usage"]["cost_usd"]), ("done", 0.5))

    def test_claude_baseline_records_no_skill(self):
        lines = [json.dumps({"type": "system", "subtype": "init", "slash_commands": ["cng-x"]})]
        self.assertEqual(run.parse_claude_stream(lines, "cng-x", False)["skill_invocations"], [])

    def test_copilot_stream_keeps_last_message_and_successful_skill_loads(self):
        lines = [json.dumps(e) for e in [
            {"type": "session.start", "data": {"sessionId": "s2"}},
            {"type": "tool.execution_start", "data": {"toolCallId": "a", "toolName": "skill", "arguments": {"skill": "cng-x"}}},
            {"type": "tool.execution_complete", "data": {"toolCallId": "a", "success": True}},
            {"type": "assistant.message", "data": {"content": "first"}},
            {"type": "assistant.message", "data": {"content": "final answer"}},
            {"type": "result", "exitCode": 0, "usage": {"premiumRequests": 15}},
        ]]
        p = run.parse_copilot_stream(lines)
        self.assertEqual(p["final_output"], "final answer")
        self.assertEqual(p["skill_invocations"], [{"name": "cng-x"}])
        self.assertEqual(p["usage"]["premium_requests"], 15)

class Results(unittest.TestCase):
    def test_tool_events_carry_raw_args_and_session_digest_stays_waza_shaped(self):
        lines = [json.dumps(e) for e in [
            {"type": "tool.execution_start", "data": {"toolCallId": "a", "toolName": "task",
                                                      "arguments": {"agent_type": "rubber-duck", "prompt": "review"}}},
            {"type": "tool.execution_complete", "data": {"toolCallId": "a", "success": True}},
        ]]
        parsed = run.parse_copilot_stream(lines)
        res = run.results_json("cng-x", {}, {"id": "t"}, 1, "p", parsed, [], 1.0, pathlib.Path("/w"), "")
        r = res["tasks"][0]["runs"][0]
        self.assertEqual(r["tool_events"][0]["args"]["agent_type"], "rubber-duck")
        self.assertNotIn("raw", r["session_digest"]["tool_calls"][0])
        self.assertEqual(res["schemaVersion"], run.RESULTS_SCHEMA)


class Workspace(unittest.TestCase):
    def test_msc_copy_drops_disable_model_invocation_and_cld_copy_keeps_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            fake_root = pathlib.Path(tmp) / "repo"
            skill = fake_root / "skills" / "cng-x"
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text("---\nname: cng-x\ndisable-model-invocation: true\n---\n\n# Body\n")
            old, run.ROOT = run.ROOT, fake_root
            try:
                for harness, sub in (("msc", ".agents/skills"), ("cld", ".claude/skills")):
                    ws = pathlib.Path(tmp) / harness
                    (ws / ".git" / "info").mkdir(parents=True)
                    run.install_skill(ws, "cng-x", harness)
                    text = (ws / sub / "cng-x" / "SKILL.md").read_text()
                    self.assertEqual("disable-model-invocation" in text, harness == "cld")
                    self.assertIn("# Body", text)
                    self.assertIn(".claude/", (ws / ".git" / "info" / "exclude").read_text())
            finally:
                run.ROOT = old

    def test_sanitize_replaces_local_paths(self):
        out = run.sanitize("/Users/you/x and /tmp/abc/ws", {"/tmp/abc": "<workspace-root>"})
        self.assertEqual(out, "~/x and <workspace-root>/ws")


class Isolation(unittest.TestCase):
    def test_the_owners_terminal_multiplexer_never_reaches_the_agent(self):
        terminal = {"REX_BLOCK": "block:x", "REX_SERVER": "unix:///s", "TMUX": "/t,1,0", "TMUX_PANE": "%1", "STY": "1.s",
                    "CMUX_WORKSPACE_ID": "W", "HERDR_ENV": "1", "ZELLIJ_SESSION_NAME": "z", "TMUXX": "kept", "HOME": "/h"}
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, terminal, clear=True):
            for harness in ("cld", "msc"):
                env = run.harness_env(harness, pathlib.Path(d), {"CNG_MOCKS": "m"}, pathlib.Path(d))
                self.assertEqual({k for k in terminal if k in env}, {"TMUXX", "HOME"}, harness)
                self.assertEqual(env["CNG_MOCKS"], "m")

    def test_a_user_level_install_that_would_be_graded_instead_stops_the_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            home, repo = pathlib.Path(tmp) / "home", pathlib.Path(tmp) / "repo"
            for root in (repo / "skills", home / ".claude" / "skills"):
                (root / "cng-x" / "__pycache__").mkdir(parents=True)
                (root / "cng-x" / "SKILL.md").write_text("---\nname: cng-x\n---\n")
            (home / ".claude" / "skills" / "cng-x" / "__pycache__" / "a.pyc").write_bytes(b"cache")
            env = {"HOME": str(home)}
            with mock.patch.object(run, "ROOT", repo):
                self.assertIsNone(run.user_install_problem("cng-x", "cld", False, env), "the same files, caches aside")
                self.assertIsNone(run.user_install_problem("cng-x", "msc", False, env), "no Copilot copy")
                self.assertIn("baseline", run.user_install_problem("cng-x", "cld", True, env))
                (home / ".claude" / "skills" / "cng-x" / "SKILL.md").write_text("---\nname: cng-x\n---\nold\n")
                self.assertIn("differs from skills/cng-x", run.user_install_problem("cng-x", "cld", False, env))
                copilot = home / ".agents" / "skills" / "cng-x"
                copilot.mkdir(parents=True)
                (copilot / "SKILL.md").write_text("old\n")
                self.assertIsNone(run.user_install_problem("cng-x", "msc", False, env), "Copilot reads the workspace first")
                self.assertIn(str(copilot), run.user_install_problem("cng-x", "msc", True, env))


if __name__ == "__main__":
    unittest.main()
