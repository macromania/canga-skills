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
   --baseline nothing is installed.
3. Builds stand-ins for every command in the eval's `command_mocks` (scripts/evals/shim.py)
   and puts them first on the agent's PATH. For cld: PATH, plus an empty
   GH_CONFIG_DIR and no GH_TOKEN/GITHUB_TOKEN. For msc: COPILOT_BASH_PATH points
   at a wrapper so only the agent's shell sees the stand-ins, and Copilot still
   signs in through the real gh as it does in a terminal. MCP servers that can
   reach GitHub are switched off (--strict-mcp-config, --disable-builtin-mcps).
4. Prompts the agent: "/<skill> <prompt>" for cld, "Use the <skill> skill.
   <prompt>" for msc, or the bare prompt for --baseline.
5. Converts the harness's JSON event stream into waza's results format and runs
   `waza grade --task <id> --results <file> --workspace <ws>`.

Raw evidence stays in results/raw/<run-id>/ (gitignored). With --publish, a
sanitized summary is written to evals/<skill>/results/<date>-<harness>[-baseline]/.

Needs PyYAML; `make eval` runs this through `uv run --with pyyaml`.
"""

from __future__ import annotations

import argparse
import datetime as dt
import glob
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
    env = dict(os.environ)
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
                    call = {"id": c.get("id", ""), "name": name, "arguments": _tool_args(name, c.get("input")), "success": True}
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
            call = {"id": d.get("toolCallId", ""), "name": name, "arguments": _tool_args(name, d.get("arguments")), "success": True}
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
                           "tool_calls": calls, "errors": parsed["errors"], "session_id": parsed["session_id"]},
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

def sanitize(text: str, replacements: dict[str, str]) -> str:
    for old, new in sorted(replacements.items(), key=lambda kv: -len(kv[0])):
        if old:
            text = text.replace(old, new)
    return re.sub(r"/(?:Users|home)/[A-Za-z0-9._-]+", "~", text)


def publish(skill: str, harness: str, baseline: bool, meta: dict, records: list[dict], replacements: dict[str, str]) -> pathlib.Path:
    day = dt.date.today().isoformat()
    folder = ROOT / "evals" / skill / "results" / f"{day}-{harness}{'-baseline' if baseline else ''}"
    folder.mkdir(parents=True, exist_ok=True)
    graded = [{"task": r["task"], "trial": r["trial"], "status": r["grade"].get("status"), "graders": r["grade"].get("graders"),
               "error": r["grade"].get("error") or r.get("error") or None} for r in records]
    runs = [{"task": r["task"], "trial": r["trial"], "prompt": r["prompt"], "duration_s": round(r["duration_s"], 1),
             "final_output": r["final_output"], "tool_calls": [{"name": c["name"], "command": c["arguments"].get("command"),
                                                                "path": c["arguments"].get("path"), "success": c["success"]}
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


# ---------- main ----------

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Run a skill's eval through msc or cld and grade it with waza.")
    ap.add_argument("--skill", required=True)
    ap.add_argument("--harness", required=True, choices=["msc", "cld"])
    ap.add_argument("--task", action="append", help="task id to run (repeatable; default: all)")
    ap.add_argument("--trials", type=int, help="trials per task (default: eval config trials_per_task)")
    ap.add_argument("--baseline", action="store_true", help="run without the skill installed")
    ap.add_argument("--publish", action="store_true", help="write a sanitized summary to evals/<skill>/results/")
    ap.add_argument("--keep", action="store_true", help="keep the temporary workspaces")
    args = ap.parse_args(argv)

    if shutil.which("waza") is None:
        sys.exit("waza is not installed: run `make install-waza`")
    eval_dir, spec, tasks = load_eval(args.skill)
    if args.task:
        tasks = [t for t in tasks if t["id"] in set(args.task)]
    if not tasks:
        sys.exit("no tasks selected")
    cfg = spec.get("config", {}) or {}
    trials = args.trials or int(cfg.get("trials_per_task", 1))
    base_argv, source = resolve_command(args.harness)
    if shutil.which(base_argv[0]) is None:
        sys.exit(f"{base_argv[0]} is not on PATH")
    run_id = f"{dt.datetime.now().strftime('%Y%m%d-%H%M%S')}-{args.harness}-{args.skill}{'-baseline' if args.baseline else ''}"
    raw_root = ROOT / "results" / "raw" / run_id
    raw_root.mkdir(parents=True)
    work_root = pathlib.Path(tempfile.mkdtemp(prefix="cng-eval-"))
    meta = {"command": shlex.join(base_argv), "command_source": source, "version": cli_version(base_argv[0]),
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
            lines = (trial_dir / "stream.jsonl").read_text().splitlines()
            parsed = (parse_claude_stream(lines, args.skill, not args.baseline) if args.harness == "cld"
                      else parse_copilot_stream(lines))
            if args.harness == "msc" and (trial_dir / "usage.json").is_file():
                try:
                    u = json.loads((trial_dir / "usage.json").read_text())
                    parsed["usage"]["premium_requests"] = u.get("totalPremiumRequestCost", parsed["usage"].get("premium_requests", 0))
                except json.JSONDecodeError:
                    pass
            invocations = read_shim_log(trial_dir)
            error = "timed out" if timed_out else ("" if code == 0 else f"harness exited {code}")
            res = results_json(args.skill, spec, task, trial, prompt_text, parsed, invocations, secs, ws, error)
            res_path = raw / "results.json"
            res_path.write_text(json.dumps(res, indent=2))
            verdict = grade(eval_dir, task["id"], res_path, ws, raw / "graded.json")
            for name in ("stream.jsonl", "stderr.txt", "shim.jsonl", "usage.json"):
                if (trial_dir / name).is_file():
                    shutil.copy2(trial_dir / name, raw / name)
            subprocess.run(["git", "-C", str(ws), "log", "--stat", "--format=commit %h %s"], stdout=open(raw / "git-log.txt", "w"),
                           stderr=subprocess.DEVNULL)
            status = verdict.get("status") or verdict.get("error")
            print(f"  {task['id']} trial {trial}: {status} in {secs:.0f}s", flush=True)
            records.append({"task": task["id"], "trial": trial, "prompt": prompt_text, "duration_s": secs, "grade": verdict,
                            "error": error, "final_output": parsed["final_output"], "tool_calls": parsed["tool_calls"],
                            "skill_invocations": parsed["skill_invocations"], "command_invocations": invocations,
                            "usage": parsed["usage"]})
    (raw_root / "records.json").write_text(json.dumps(records, indent=2, default=str))
    replacements = {str(work_root): "<workspace-root>", str(ROOT): "<repo>", str(pathlib.Path.home()): "~"}
    if args.publish:
        folder = publish(args.skill, args.harness, args.baseline, meta, records, replacements)
        print(f"published {folder.relative_to(ROOT)}")
    if not args.keep:
        shutil.rmtree(work_root, ignore_errors=True)
    else:
        print(f"workspaces kept in {work_root}")
    passed = sum(1 for r in records if r["grade"].get("status") == "passed")
    print(f"done: {passed}/{len(records)} run(s) passed; raw evidence in {raw_root.relative_to(ROOT)}")
    return 0 if passed == len(records) else 1


if __name__ == "__main__":
    sys.exit(main())
