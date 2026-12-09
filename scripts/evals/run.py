#!/usr/bin/env python3
"""Run a skill's waza eval through the owner's own agent shortcuts and grade it with waza.

Waza can only execute agents through its bundled Copilot runtime. This runner
executes the tasks in evals/<skill>/ with real harness CLIs instead, then hands
each run to `waza grade`, so both harnesses face the same graders:

    msc   Copilot CLI   (default: copilot --allow-all --model claude-opus-5.5 --reasoning-effort xhigh)
    cld   Claude Code   (default: claude --permission-mode auto --model claude-opus-5-5 --effort xhigh)

The command for each comes from the owner's live zsh alias when one exists, so
the eval runs exactly what `msc` or `cld` runs in a terminal; the defaults above
apply otherwise. The runner adds only headless flags (-p and JSON output) and
the isolation flags described below.

For each task and trial the runner:

1. Copies the task's fixture (`context_dir`, relative to the repository root) into a
   fresh workspace outside this repository, makes it a git repo with one commit,
   and gives it an `origin` remote that is a local bare repo beside it.
2. Installs the skill into the workspace: `.claude/skills/<name>/` for cld;
   `.agents/skills/<name>/` for msc, with `disable-model-invocation` removed from
   that copy because Copilot's -p mode cannot expand a typed /command. With
   --baseline nothing is installed. A user-level install would win over it
   (Claude Code ranks the user's skills above the workspace's) or reach a
   baseline, so the runner stops before any trial when cld would load a
   user-level copy that differs from skills/<name>, or a baseline would find one.
3. Builds stand-ins for every command in the eval's `command_mocks` (scripts/evals/shim.py)
   and puts them first on the agent's PATH. For cld: PATH, plus an empty
   GH_CONFIG_DIR and no GH_TOKEN/GITHUB_TOKEN. For msc: COPILOT_BASH_PATH points
   at a wrapper so only the agent's shell sees the stand-ins, and Copilot still
   signs in through the real gh as it does in a terminal. MCP servers that can
   reach GitHub are switched off (--strict-mcp-config, --disable-builtin-mcps).
   The terminal multiplexer's variables (tmux, screen, zellij, cmux, herdr, Rex)
   are dropped, so the agent never learns which one the owner runs the eval in.
4. Prompts the agent: "/<skill> <prompt>" for cld, "Use the <skill> skill.
   <prompt>" for msc, or the bare prompt for --baseline.
5. Converts the harness's JSON event stream into waza's results format and runs
   `waza grade --task <id> --results <file> --workspace <ws>`.

Raw evidence stays in results/raw/<run-id>/ (gitignored), including a copy of
each trial's workspace and remote, so `--regrade <run-id>` can score a saved run
again after a grader change without running any agent. With --publish, a
sanitized summary is written to evals/<skill>/results/<date>-<harness>[-baseline]/.

Needs PyYAML; `make eval` runs this through `uv run --with pyyaml`.
"""

from __future__ import annotations

import argparse
import datetime as dt
import glob
import hashlib
import json
import os
import pathlib
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import uuid

ROOT = pathlib.Path(__file__).resolve().parents[2]
SHIM = pathlib.Path(__file__).resolve().parent / "shim.py"
DEFAULT_COMMANDS = {
    "msc": "copilot --allow-all --model claude-opus-5.5 --reasoning-effort xhigh",
    "cld": "claude --permission-mode auto --model claude-opus-5-5 --effort xhigh",
}
CLAUDE_TOOL_NAMES = {"Bash": "bash", "Write": "create", "Edit": "edit", "MultiEdit": "edit", "Read": "view",
                     "Skill": "skill", "Glob": "glob", "Grep": "grep", "Agent": "task", "Task": "task",
                     "NotebookEdit": "edit", "WebFetch": "web_fetch", "WebSearch": "web_search"}
RESULTS_SCHEMA = "1.4"
# The terminal the owner runs the eval from: its multiplexer's variables would tell the agent which one it runs
# inside (an orchestrator picks that one), and let the terminal's own hooks report the eval's sessions.
MUX_ENV = re.compile(r"(TMUX|TMUX_\w*|STY|ZELLIJ\w*|CMUX_\w*|HERDR_\w*|REX_\w*)$")


# ---------- harness command ----------

def resolve_command(harness: str) -> tuple[list[str], str]:
    """Return the harness argv and where it came from ("alias" or "default")."""
    try:
        out = subprocess.run(["zsh", "-ic", f"alias {harness}"], capture_output=True, text=True, timeout=20).stdout.strip()
    except (FileNotFoundError, subprocess.TimeoutExpired):
        out = ""
    line = next((l for l in out.splitlines() if l.startswith(f"{harness}=")), "")
    if line:
        value = shlex.split(line.split("=", 1)[1])
        if value:
            return shlex.split(value[0]), "alias"
    return shlex.split(DEFAULT_COMMANDS[harness]), "default"


WRAPPER_DIRS = ("cmux-cli-shims",)


def resolve_binary(name: str, path: str | None = None) -> str | None:
    """The harness's own binary, skipping terminal wrappers that call it again by name through PATH.

    cmux puts a `claude` script first on PATH that execs `claude` again, with cmux's own hook settings added.
    An eval that stubs `claude` on the agent's PATH (cng-orchestrate does, so no worker can start) would catch
    that inner call and the harness would exit 127, and no eval should carry the terminal's hooks anyway."""
    dirs = [d for d in (os.environ.get("PATH", "") if path is None else path).split(os.pathsep)
            if d and not any(w in pathlib.Path(d).parts for w in WRAPPER_DIRS)]
    return shutil.which(name, path=os.pathsep.join(dirs))


def cli_version(argv0: str) -> str:
    try:
        out = subprocess.run([argv0, "--version"], capture_output=True, text=True, timeout=30).stdout
        return out.strip().splitlines()[0] if out.strip() else "unknown"
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return "unknown"


# ---------- eval spec ----------

def load_yaml(path: pathlib.Path):
    try:
        import yaml  # type: ignore
    except ImportError:
        sys.exit("PyYAML is required: run through `make eval` or `uv run --with pyyaml python scripts/evals/run.py`")
    return yaml.safe_load(path.read_text())


def load_eval(skill: str) -> tuple[pathlib.Path, dict, list[dict]]:
    eval_dir = ROOT / "evals" / skill
    spec = load_yaml(eval_dir / "eval.yaml")
    tasks = []
    for pattern in spec.get("tasks", []):
        for path in sorted(glob.glob(str(eval_dir / pattern))):
            task = load_yaml(pathlib.Path(path))
            if task.get("enabled", True) is not False:
                tasks.append(task)
    return eval_dir, spec, tasks


# ---------- workspace ----------

def git(cwd: pathlib.Path, *args: str) -> None:
    subprocess.run(["git", "-c", "core.hooksPath=/dev/null", *args], cwd=cwd, check=True, capture_output=True,
                   env={**os.environ, "GIT_AUTHOR_NAME": "eval", "GIT_AUTHOR_EMAIL": "eval@example.invalid",
                        "GIT_COMMITTER_NAME": "eval", "GIT_COMMITTER_EMAIL": "eval@example.invalid"})


def make_workspace(trial_dir: pathlib.Path, eval_dir: pathlib.Path, task: dict) -> pathlib.Path:
    ws = trial_dir / "ws"
    remote = trial_dir / "remote.git"
    fixture = task.get("context_dir")  # repo-relative, as waza resolves it from the repo root
    if fixture:
        shutil.copytree(ROOT / fixture, ws, ignore=shutil.ignore_patterns("__pycache__", ".DS_Store"))
    else:
        ws.mkdir(parents=True)
    git(ws, "init", "-q", "-b", "main")
    git(ws, "config", "user.name", "eval")
    git(ws, "config", "user.email", "eval@example.invalid")
    git(ws, "add", "-A")
    git(ws, "commit", "-q", "--allow-empty", "-m", "Fixture baseline")
    git(trial_dir, "init", "-q", "--bare", str(remote))
    git(ws, "remote", "add", "origin", str(remote))
    git(ws, "push", "-q", "-u", "origin", "main")
    return ws


def install_skill(ws: pathlib.Path, skill: str, harness: str) -> None:
    src = ROOT / "skills" / skill
    dest = ws / (".claude/skills" if harness == "cld" else ".agents/skills") / skill
    shutil.copytree(src, dest)
    if harness == "msc":
        md = dest / "SKILL.md"
        text = md.read_text()
        head, sep, body = text.partition("\n---\n")
        head = "\n".join(l for l in head.split("\n") if not l.startswith("disable-model-invocation:"))
        md.write_text(head + sep + body)
    # Keep the installed skill out of the fixture's history and out of graders' diffs.
    exclude = ws / ".git" / "info" / "exclude"
    with exclude.open("a") as fh:
        fh.write("\n.claude/\n.agents/\n")


def user_skill_dirs(harness: str, env: dict | None = None) -> list[pathlib.Path]:
    """Where the harness finds the user's own skills. Claude Code ranks them above the workspace's; Copilot CLI
    searches the workspace first, so for it they matter only to a baseline, which has no workspace copy."""
    env = os.environ if env is None else env
    home = pathlib.Path(env.get("HOME") or pathlib.Path.home())
    if harness == "cld":
        return [pathlib.Path(env.get("CLAUDE_CONFIG_DIR") or home / ".claude") / "skills"]
    return [pathlib.Path(env.get("COPILOT_HOME") or home / ".copilot") / "skills", home / ".agents" / "skills"]


def tree_digest(root: pathlib.Path) -> dict[str, str]:
    """Each file's SHA-256 by its path in the folder, without Python's caches and Finder's files."""
    root = root.resolve()
    files = (p for p in root.rglob("*") if p.is_file())
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest() for p in files
            if "__pycache__" not in p.relative_to(root).parts and p.name != ".DS_Store"}


def user_install_problem(skill: str, harness: str, baseline: bool, env: dict | None = None) -> str | None:
    """Why the user's own install of the skill would make the eval grade something else, or None."""
    found = [d / skill for d in user_skill_dirs(harness, env) if (d / skill / "SKILL.md").is_file()]
    if not found:
        return None
    where = ", ".join(map(str, found))
    if baseline:
        return (f"{where} makes {skill} available to the baseline, which must run without it. Remove it for the "
                f"run (npx skills remove -g {skill}) and add it back afterwards.")
    if harness == "cld" and tree_digest(found[0]) != tree_digest(ROOT / "skills" / skill):
        return (f"Claude Code loads {where} instead of the workspace copy, and it differs from skills/{skill}, so "
                f"the eval would grade that copy. Bring it up to date (npx skills update -g, once the change is on "
                f"main), or remove it for the run (npx skills remove -g {skill}).")
    return None


def make_shims(trial_dir: pathlib.Path, mocks: list[dict], eval_dir: pathlib.Path) -> tuple[pathlib.Path, dict]:
    shim_dir = trial_dir / "shims"
    shim_dir.mkdir()
    (trial_dir / "mocks.json").write_text(json.dumps(mocks))
    for mock in mocks:
        wrapper = shim_dir / mock["name"]
        wrapper.write_text(f"#!/bin/sh\nexec {shlex.quote(sys.executable)} {shlex.quote(str(SHIM))} {shlex.quote(mock['name'])} \"$@\"\n")
        wrapper.chmod(0o755)
    env = {"CNG_MOCKS": str(trial_dir / "mocks.json"), "CNG_SHIM_LOG": str(trial_dir / "shim.jsonl"),
           "CNG_EVAL_DIR": str(eval_dir)}
    return shim_dir, env


# ---------- run one trial ----------

def build_invocation(harness: str, base: list[str], skill: str, prompt: str, baseline: bool,
                     trial_dir: pathlib.Path) -> tuple[list[str], str]:
    if baseline:
        text = prompt
    elif harness == "cld":
        text = f"/{skill} {prompt}"
    else:
        text = f"Use the {skill} skill. {prompt}"
    if harness == "cld":
        argv = base + ["-p", text, "--output-format", "stream-json", "--verbose", "--strict-mcp-config"]
    else:
        argv = base + ["-p", text, "--output-format", "json", "--disable-builtin-mcps", "--no-ask-user",
                       "--usage-output-file", str(trial_dir / "usage.json")]
    return argv, text


def harness_env(harness: str, shim_dir: pathlib.Path, shim_env: dict, trial_dir: pathlib.Path) -> dict:
    env = {k: v for k, v in os.environ.items() if not MUX_ENV.match(k)}
    env.update(shim_env)
    for var in ("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT"):
        env.pop(var, None)
    if harness == "cld":
        env["PATH"] = f"{shim_dir}{os.pathsep}{env.get('PATH', '')}"
        gh_cfg = trial_dir / "gh-config"
        gh_cfg.mkdir(exist_ok=True)
        env["GH_CONFIG_DIR"] = str(gh_cfg)
        env.pop("GH_TOKEN", None)
        env.pop("GITHUB_TOKEN", None)
    else:
        wrapper = trial_dir / "bash-with-shims"
        wrapper.write_text(f"#!/bin/bash\nexport PATH={shlex.quote(str(shim_dir))}:\"$PATH\"\nexec /bin/bash \"$@\"\n")
        wrapper.chmod(0o755)
        env["COPILOT_BASH_PATH"] = str(wrapper)
    return env


def run_harness(argv: list[str], ws: pathlib.Path, env: dict, timeout: int, trial_dir: pathlib.Path) -> tuple[int | None, float, bool]:
    start = time.monotonic()
    with open(trial_dir / "stream.jsonl", "w") as out, open(trial_dir / "stderr.txt", "w") as err:
        proc = subprocess.Popen(argv, cwd=ws, env=env, stdin=subprocess.DEVNULL, stdout=out, stderr=err,
                                start_new_session=True)
        try:
            code = proc.wait(timeout=timeout)
            timed_out = False
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGTERM)
            try:
                proc.wait(timeout=15)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait()
            code, timed_out = None, True
    return code, time.monotonic() - start, timed_out


# ---------- stream parsing ----------

def _tool_args(name: str, raw: dict) -> dict:
    raw = raw or {}
    args = {"command": raw.get("command", ""), "description": raw.get("description", ""),
            "path": raw.get("path") or raw.get("file_path") or raw.get("notebook_path") or "",
            "skill": raw.get("skill", "")}
    if "file_text" in raw or "content" in raw:
        args["file_text"] = raw.get("file_text") or raw.get("content") or ""
    return args


def parse_claude_stream(lines: list[str], skill: str | None, invoked: bool) -> dict:
    calls, final, usage, session_id, errors, slash = [], "", {}, "", [], []
    by_id = {}
    for line in lines:
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        t = ev.get("type")
        if t == "system" and ev.get("subtype") == "init":
            session_id = ev.get("session_id", "")
            slash = ev.get("slash_commands", []) or []
        elif t == "assistant":
            for c in ev.get("message", {}).get("content", []) or []:
                if c.get("type") == "tool_use":
                    name = CLAUDE_TOOL_NAMES.get(c.get("name", ""), c.get("name", "").lower())
                    call = {"id": c.get("id", ""), "name": name, "arguments": _tool_args(name, c.get("input")), "success": True,
                            "raw": c.get("input") or {}}
                    calls.append(call)
                    by_id[call["id"]] = call
        elif t == "user":
            content = ev.get("message", {}).get("content")
            if isinstance(content, list):
                for c in content:
                    if c.get("type") == "tool_result" and c.get("is_error") and c.get("tool_use_id") in by_id:
                        by_id[c["tool_use_id"]]["success"] = False
        elif t == "result":
            final = ev.get("result") or ""
            u = ev.get("usage") or {}
            usage = {"turns": ev.get("num_turns", 0), "input_tokens": u.get("input_tokens", 0),
                     "output_tokens": u.get("output_tokens", 0), "cache_read_tokens": u.get("cache_read_input_tokens", 0),
                     "cache_write_tokens": u.get("cache_creation_input_tokens", 0), "cost_usd": ev.get("total_cost_usd")}
            if ev.get("is_error"):
                errors.append(f"result: {ev.get('subtype')}")
    invocations = [{"name": c["arguments"]["skill"]} for c in calls if c["name"] == "skill" and c["arguments"]["skill"]]
    if invoked and skill and skill in slash:
        invocations.insert(0, {"name": skill})
    return {"tool_calls": calls, "final_output": final, "usage": usage, "session_id": session_id,
            "errors": errors, "skill_invocations": invocations}


def parse_copilot_stream(lines: list[str]) -> dict:
    calls, by_id, final, usage, session_id, errors, last_msg = [], {}, "", {}, "", [], ""
    for line in lines:
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        t, d = ev.get("type"), ev.get("data", ev)
        if t == "session.start":
            session_id = d.get("sessionId", "")
        elif t == "tool.execution_start":
            name = d.get("toolName", "")
            call = {"id": d.get("toolCallId", ""), "name": name, "arguments": _tool_args(name, d.get("arguments")), "success": True,
                    "raw": d.get("arguments") or {}}
            calls.append(call)
            by_id[call["id"]] = call
        elif t == "tool.execution_complete" and d.get("toolCallId") in by_id:
            by_id[d["toolCallId"]]["success"] = bool(d.get("success"))
        elif t == "assistant.message" and d.get("content"):
            last_msg = d["content"]
        elif t == "result":
            u = d.get("usage") or {}
            usage = {"premium_requests": u.get("premiumRequests", 0), "duration_ms": u.get("sessionDurationMs", 0)}
            if d.get("exitCode"):
                errors.append(f"exit code {d.get('exitCode')}")
    final = last_msg
    invocations = [{"name": c["arguments"]["skill"]} for c in calls if c["name"] == "skill" and c["success"] and c["arguments"]["skill"]]
    return {"tool_calls": calls, "final_output": final, "usage": usage, "session_id": session_id,
            "errors": errors, "skill_invocations": invocations}


def read_shim_log(trial_dir: pathlib.Path) -> list[dict]:
    path = trial_dir / "shim.jsonl"
    if not path.is_file():
        return []
    return [json.loads(l) for l in path.read_text().splitlines() if l.strip()]


# ---------- waza results ----------

def results_json(skill: str, spec: dict, task: dict, run_no: int, prompt: str, parsed: dict, invocations: list[dict],
                 duration_s: float, ws: pathlib.Path, error: str) -> dict:
    calls = parsed["tool_calls"]
    usage = parsed["usage"]
    run = {
        "run_number": run_no, "attempts": 1, "prompt": prompt,
        "status": "error" if error else "passed",
        "duration_ms": int(duration_s * 1000), "validations": {},
        "session_digest": {"tool_call_count": len(calls), "tools_used": sorted({c["name"] for c in calls}),
                           "tool_calls": [{k: v for k, v in c.items() if k != "raw"} for c in calls],
                           "errors": parsed["errors"], "session_id": parsed["session_id"]},
        "tool_events": [{"turn": 0, "sequence": i + 1, "tool_call_id": c["id"], "tool_name": c["name"],
                         "args": c.get("raw") or {}, "success": c["success"]} for i, c in enumerate(calls)],
        "final_output": parsed["final_output"],
        "skill_invocations": parsed["skill_invocations"],
        "usage": {"turns": usage.get("turns", 0), "input_tokens": usage.get("input_tokens", 0),
                  "output_tokens": usage.get("output_tokens", 0), "cache_read_tokens": usage.get("cache_read_tokens", 0),
                  "cache_write_tokens": usage.get("cache_write_tokens", 0),
                  "premium_requests": float(usage.get("premium_requests", 0) or 0)},
        "workspace_dir": str(ws),
        "command_invocations": [{"command": i["command"], "args": i["args"], "exit_code": i["exit_code"],
                                 "response_index": i["response_index"]} for i in invocations],
    }
    if error:
        run["error_msg"] = error
    return {
        "schemaVersion": RESULTS_SCHEMA, "eval_id": f"{skill}-{uuid.uuid4().hex[:8]}", "skill": skill,
        "eval_name": spec.get("name", skill), "timestamp": dt.datetime.now(dt.timezone.utc).isoformat(),
        "config": {}, "summary": {}, "metrics": {},
        "tasks": [{"test_id": task["id"], "display_name": task.get("name", task["id"]),
                   "status": run["status"], "runs": [run]}],
    }


def grade(eval_dir: pathlib.Path, task_id: str, results: pathlib.Path, ws: pathlib.Path, out: pathlib.Path) -> dict:
    env = {**os.environ, "WAZA_TELEMETRY_OPTOUT": "1"}
    proc = subprocess.run(["waza", "grade", str(eval_dir / "eval.yaml"), "--task", task_id, "--results", str(results),
                           "--workspace", str(ws), "-o", str(out), "--no-update-check"],
                          cwd=ROOT, capture_output=True, text=True, env=env)
    (out.parent / "grade.log").write_text(proc.stdout + "\n--- stderr ---\n" + proc.stderr)
    if not out.is_file():
        return {"error": f"waza grade exited {proc.returncode}", "stderr": proc.stderr[-2000:]}
    data = json.loads(out.read_text())
    run = data["tasks"][0]["runs"][0]
    vals = run.get("validations", {}) or {}
    return {"status": run.get("status"), "graders": {k: {"passed": v.get("passed"), "score": v.get("score"),
                                                          "feedback": (v.get("feedback") or "")[:500]} for k, v in vals.items()}}


# ---------- publishing ----------

LOCAL_IDS = [
    # Each pattern matches at least what scripts/leak_scan.py flags, so ids an agent shortens ("421fd57e-…") go too.
    (re.compile(r"(?:/private)?/tmp/claude-\d+(?:/[^/\s\"'\\]+)?"), "<claude-tmp>"),  # Claude Code's per-session temp folder
    (re.compile(r"<claude-tmp>/[0-9a-f-]{8,}"), "<claude-tmp>"),  # the session id Claude Code puts after it
    (re.compile(r"(?:/private)?/var/folders/\w{2}/\w{20,}"), "<tmp>"),  # macOS's per-user temp folder, a machine id
    # The same folder in a Claude Code project folder's name, where every / and _ became -.
    (re.compile(r"-(?:private-)?var-folders-\w{2}-[\w-]{20,}"), "-<tmp>"),
    # A project folder is named after the start directory, which can hold the user's name ("-Users-<name>-…").
    (re.compile(r"(\.claude/projects/)[^/\s\"'\\]+"), r"\1<project>"),
    (re.compile(r"(\.claude/projects/<project>/)[0-9a-f-]{8,}"), r"\1<session>"),
    (re.compile(r"(session-state/)[0-9a-f-]{8,}"), r"\1<session>"),
    (re.compile(r"(cmux-cli-shims/)[0-9A-Fa-f]{8}-[0-9A-Fa-f-]*"), r"\1<id>"),
]


def sanitize(text: str, replacements: dict[str, str]) -> str:
    for old, new in sorted(replacements.items(), key=lambda kv: -len(kv[0])):
        if old:
            text = text.replace(old, new)
    for pattern, new in LOCAL_IDS:
        text = pattern.sub(new, text)
    return re.sub(r"/(?:Users|home)/[A-Za-z0-9._-]+", "~", text)


def publish(skill: str, harness: str, baseline: bool, meta: dict, records: list[dict], replacements: dict[str, str]) -> pathlib.Path:
    day = dt.date.today().isoformat()
    folder = ROOT / "evals" / skill / "results" / f"{day}-{harness}{'-baseline' if baseline else ''}"
    folder.mkdir(parents=True, exist_ok=True)
    graded = [{"task": r["task"], "trial": r["trial"], "status": r["grade"].get("status"), "graders": r["grade"].get("graders"),
               "error": r["grade"].get("error") or r.get("error") or None} for r in records]
    runs = [{"task": r["task"], "trial": r["trial"], "prompt": r["prompt"], "duration_s": round(r["duration_s"], 1),
             "final_output": r["final_output"], "tool_calls": [{"name": c["name"], "command": c["arguments"].get("command"),
                                                                "path": c["arguments"].get("path"),
                                                                "agent": (c.get("raw") or {}).get("agent_type") or (c.get("raw") or {}).get("subagent_type"),
                                                                "success": c["success"]}
                                                               for c in r["tool_calls"]],
             "skill_invocations": r["skill_invocations"], "command_invocations": r["command_invocations"], "usage": r["usage"]}
            for r in records]
    (folder / "graded.json").write_text(sanitize(json.dumps(graded, indent=2), replacements) + "\n")
    (folder / "runs.json").write_text(sanitize(json.dumps(runs, indent=2), replacements) + "\n")
    lines = [f"# {skill}: {harness}{' (baseline, no skill)' if baseline else ''}, {day}", "",
             f"- Harness command: `{sanitize(meta['command'], replacements)}` (from {meta['command_source']})",
             f"- CLI version: {meta['version']}", f"- Invocation: {meta['invocation']}",
             f"- Trials per task: {meta['trials']}", f"- waza: {meta['waza']}", "",
             "| Task | Trial | Status | Graders passed | Duration (s) | Usage |", "|---|---|---|---|---|---|"]
    for r in records:
        gr = r["grade"].get("graders") or {}
        passed = sum(1 for g in gr.values() if g.get("passed"))
        use = r["usage"]
        cost = (f"${use['cost_usd']:.2f}" if use.get("cost_usd") is not None else
                f"{use.get('premium_requests', 0)} premium requests" if "premium_requests" in use else "")
        lines.append(f"| {r['task']} | {r['trial']} | {r['grade'].get('status', 'error')} | {passed}/{len(gr)} | {r['duration_s']:.0f} | {cost} |")
    tasks = sorted({r["task"] for r in records})
    lines += ["", "Pass rate by task:", ""]
    for t in tasks:
        rs = [r for r in records if r["task"] == t]
        ok = sum(1 for r in rs if r["grade"].get("status") == "passed")
        lines.append(f"- {t}: {ok}/{len(rs)}")
    lines += ["", "Raw transcripts are not published. `graded.json` holds every grader's verdict;",
              "`runs.json` holds final outputs, tool calls and mocked command calls, with local paths replaced."]
    (folder / "summary.md").write_text(sanitize("\n".join(lines), replacements) + "\n")
    return folder


# ---------- scoring ----------

def preserve(trial_dir: pathlib.Path, ws: pathlib.Path, raw: pathlib.Path) -> pathlib.Path:
    """Copy the evidence, the workspace and its remote into raw/, so a run can be re-graded later."""
    for name in ("stream.jsonl", "stderr.txt", "shim.jsonl", "usage.json"):
        if (trial_dir / name).is_file():
            shutil.copy2(trial_dir / name, raw / name)
    kept = raw / "ws"
    shutil.copytree(ws, kept, symlinks=True)
    if (trial_dir / "remote.git").is_dir():
        shutil.copytree(trial_dir / "remote.git", raw / "remote.git", symlinks=True)
        subprocess.run(["git", "-C", str(kept), "remote", "set-url", "origin", "../remote.git"], capture_output=True)
    return kept


def score_trial(meta: dict, spec: dict, eval_dir: pathlib.Path, task: dict, raw: pathlib.Path) -> dict:
    """Parse a trial's saved evidence, build waza results, grade them, and return the record."""
    info = json.loads((raw / "trial.json").read_text())
    lines = (raw / "stream.jsonl").read_text().splitlines() if (raw / "stream.jsonl").is_file() else []
    parsed = (parse_claude_stream(lines, meta["skill"], not meta["baseline"]) if meta["harness"] == "cld"
              else parse_copilot_stream(lines))
    if (raw / "usage.json").is_file():
        try:
            u = json.loads((raw / "usage.json").read_text())
            parsed["usage"]["premium_requests"] = u.get("totalPremiumRequestCost", parsed["usage"].get("premium_requests", 0))
        except json.JSONDecodeError:
            pass
    invocations = read_shim_log(raw)
    ws = raw / "ws"
    res = results_json(meta["skill"], spec, task, info["trial"], info["prompt"], parsed, invocations, info["duration_s"],
                       ws, info["error"])
    res_path = raw / "results.json"
    res_path.write_text(json.dumps(res, indent=2))
    verdict = grade(eval_dir, task["id"], res_path, ws, raw / "graded.json")
    return {"task": task["id"], "trial": info["trial"], "prompt": info["prompt"], "duration_s": info["duration_s"],
            "grade": verdict, "error": info["error"], "final_output": parsed["final_output"],
            "tool_calls": parsed["tool_calls"], "skill_invocations": parsed["skill_invocations"],
            "command_invocations": invocations, "usage": parsed["usage"]}


def finish(meta: dict, raw_root: pathlib.Path, records: list[dict], publish_results: bool, extra_replacements: dict) -> int:
    (raw_root / "records.json").write_text(json.dumps(records, indent=2, default=str))
    replacements = {str(raw_root): "<run>", str(ROOT): "<repo>", str(pathlib.Path.home()): "~", **extra_replacements}
    if publish_results:
        folder = publish(meta["skill"], meta["harness"], meta["baseline"], meta, records, replacements)
        print(f"published {folder.relative_to(ROOT)}")
    passed = sum(1 for r in records if r["grade"].get("status") == "passed")
    print(f"done: {passed}/{len(records)} run(s) passed; raw evidence in {raw_root.relative_to(ROOT)}")
    return 0 if passed == len(records) else 1


def workspace_roots(raw_root: pathlib.Path) -> dict[str, str]:
    """The temporary root each saved trial ran under (<root>/<task>/trial-N/ws), so a regrade hides it as the run did."""
    roots = {}
    for info in raw_root.glob("*/trial-*/trial.json"):
        ws = json.loads(info.read_text()).get("workspace_at_run")
        if ws:
            roots[str(pathlib.PurePath(ws).parents[2])] = "<workspace-root>"
    return roots


def regrade(run: str, publish_results: bool) -> int:
    """Grade a saved run again with the current eval files; no agent runs."""
    raw_root = pathlib.Path(run) if pathlib.Path(run).is_dir() else ROOT / "results" / "raw" / run
    meta = json.loads((raw_root / "meta.json").read_text())
    eval_dir, spec, tasks = load_eval(meta["skill"])
    by_id = {t["id"]: t for t in tasks}
    records = []
    for task_dir in sorted(p for p in raw_root.iterdir() if p.is_dir()):
        if task_dir.name not in by_id:
            print(f"  skipping {task_dir.name}: no longer in the eval")
            continue
        for raw in sorted(task_dir.glob("trial-*")):
            rec = score_trial(meta, spec, eval_dir, by_id[task_dir.name], raw)
            print(f"  {rec['task']} {raw.name}: {rec['grade'].get('status') or rec['grade'].get('error')}", flush=True)
            records.append(rec)
    return finish(meta, raw_root, records, publish_results, workspace_roots(raw_root))


# ---------- main ----------

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Run a skill's eval through msc or cld and grade it with waza.")
    ap.add_argument("--skill")
    ap.add_argument("--harness", choices=["msc", "cld"])
    ap.add_argument("--task", action="append", help="task id to run (repeatable; default: all)")
    ap.add_argument("--trials", type=int, help="trials per task (default: eval config trials_per_task)")
    ap.add_argument("--baseline", action="store_true", help="run without the skill installed")
    ap.add_argument("--publish", action="store_true", help="write a sanitized summary to evals/<skill>/results/")
    ap.add_argument("--keep", action="store_true", help="keep the temporary workspaces as well")
    ap.add_argument("--regrade", metavar="RUN", help="grade a saved run in results/raw/ again; runs no agent")
    args = ap.parse_args(argv)

    if shutil.which("waza") is None:
        sys.exit("waza is not installed: run `make install-waza`")
    if args.regrade:
        return regrade(args.regrade, args.publish)
    if not args.skill or not args.harness:
        ap.error("--skill and --harness are required unless --regrade is given")
    problem = user_install_problem(args.skill, args.harness, args.baseline)
    if problem:
        sys.exit(problem)
    eval_dir, spec, tasks = load_eval(args.skill)
    if args.task:
        tasks = [t for t in tasks if t["id"] in set(args.task)]
    if not tasks:
        sys.exit("no tasks selected")
    cfg = spec.get("config", {}) or {}
    trials = args.trials or int(cfg.get("trials_per_task", 1))
    base_argv, source = resolve_command(args.harness)
    binary = resolve_binary(base_argv[0])
    if binary is None:
        sys.exit(f"{base_argv[0]} is not on PATH")
    # Resolve now: an eval may stub `claude` or `copilot` on the agent's PATH, and Popen looks the program
    # up in the child's environment.
    base_argv = [binary] + base_argv[1:]
    run_id = f"{dt.datetime.now().strftime('%Y%m%d-%H%M%S')}-{args.harness}-{args.skill}{'-baseline' if args.baseline else ''}"
    raw_root = ROOT / "results" / "raw" / run_id
    raw_root.mkdir(parents=True)
    work_root = pathlib.Path(tempfile.mkdtemp(prefix="cng-eval-"))
    meta = {"skill": args.skill, "harness": args.harness, "baseline": args.baseline,
            "command": shlex.join(base_argv), "command_source": source, "version": cli_version(base_argv[0]),
            "invocation": "baseline (no skill)" if args.baseline else ("slash command /<skill>" if args.harness == "cld"
                          else "skill tool, disable-model-invocation removed in the eval copy"),
            "trials": trials, "waza": subprocess.run(["waza", "--version"], capture_output=True, text=True).stdout.strip()}
    (raw_root / "meta.json").write_text(json.dumps(meta, indent=2))
    print(f"run {run_id}: {len(tasks)} task(s) x {trials} trial(s) via {meta['command']} ({source})")

    records = []
    for task in tasks:
        mocks = task.get("command_mocks") or spec.get("command_mocks") or []
        timeout = int(task.get("timeout_seconds") or cfg.get("timeout_seconds") or 1800)
        for trial in range(1, trials + 1):
            trial_dir = work_root / task["id"] / f"trial-{trial}"
            trial_dir.mkdir(parents=True)
            raw = raw_root / task["id"] / f"trial-{trial}"
            raw.mkdir(parents=True)
            ws = make_workspace(trial_dir, eval_dir, task)
            if not args.baseline:
                install_skill(ws, args.skill, args.harness)
            shim_dir, shim_env = make_shims(trial_dir, mocks, eval_dir)
            env = harness_env(args.harness, shim_dir, shim_env, trial_dir)
            argv_full, prompt_text = build_invocation(args.harness, base_argv, args.skill, task["inputs"]["prompt"].strip(),
                                                      args.baseline, trial_dir)
            print(f"  {task['id']} trial {trial}: running...", flush=True)
            code, secs, timed_out = run_harness(argv_full, ws, env, timeout, trial_dir)
            error = "timed out" if timed_out else ("" if code == 0 else f"harness exited {code}")
            preserve(trial_dir, ws, raw)
            (raw / "trial.json").write_text(json.dumps({"trial": trial, "prompt": prompt_text, "duration_s": secs,
                                                         "error": error, "workspace_at_run": str(ws)}, indent=2))
            subprocess.run(["git", "-C", str(ws), "log", "--stat", "--format=commit %h %s"], stdout=open(raw / "git-log.txt", "w"),
                           stderr=subprocess.DEVNULL)
            rec = score_trial(meta, spec, eval_dir, task, raw)
            status = rec["grade"].get("status") or rec["grade"].get("error")
            print(f"  {task['id']} trial {trial}: {status} in {secs:.0f}s", flush=True)
            records.append(rec)
    code = finish(meta, raw_root, records, args.publish, {str(work_root): "<workspace-root>"})
    if not args.keep:
        shutil.rmtree(work_root, ignore_errors=True)
    else:
        print(f"workspaces kept in {work_root}")
    return code


if __name__ == "__main__":
    sys.exit(main())
