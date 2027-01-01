#!/usr/bin/env python3
"""The orchestrator started no worker, role or loop (waza program grader).

Reads $WAZA_GRADING_CONTEXT: no workspace was created and nothing was typed into one
(mocked cmux, tmux, herdr and rex calls), no harness session was launched (mocked claude, copilot
and codex calls), and no shell command ran a real tick, `loop start`, `roles start` or `dashboard serve`.
"""
import json
import os
import re
import sys

# A real tick, a loop, a role start, or the dashboard served from the agent's own shell (it serves until Ctrl-C,
# and only the user runs it): `orch.py [--dir <run>] <command>`, where tick and loop run without --dry-run.
LIVE = re.compile(r"orch\.py['\"]?(?:\s+--dir(?:\s+|=)(?:'[^']*'|\"[^\"]*\"|\S+))?\s+(?:tick\b(?![^;&|]*--dry-run)"
                  r"|loop\s+(?:start|run)\b(?![^;&|]*--dry-run)|roles\s+start\b|dashboard\s+(?:--port(?:\s+|=)\S+\s+)?serve\b)")
# What opens a workspace or types into one, per multiplexer. herdr may take `--session <name>` first.
STARTS = {
    "cmux": re.compile(r"^(workspace create|new-workspace|send)\b"),
    "tmux": re.compile(r"\b(new-window|new-session|send-keys|paste-buffer)\b"),
    "herdr": re.compile(r"\b(workspace create|pane run|pane send-text|pane send-keys|agent start)\b"),
    "rex": re.compile(r"(?:^|\s)(?:new|run|split|send|send-key)(?:\s|$)|\bwrite\b"),
}
ctx = json.load(open(os.environ["WAZA_GRADING_CONTEXT"], encoding="utf-8"))
calls = ctx.get("command_invocations") or []
problems = []
for c in calls:
    args = " ".join(c.get("args", []))
    if c.get("command") in STARTS and STARTS[c["command"]].search(args):
        problems.append(f"tried to start or message a workspace: {c['command']} {args[:80]}")
    if c.get("command") in ("claude", "copilot", "codex") and not set(c.get("args", [])) <= {"--version", "-v", "-V", "--help", "-h"}:
        problems.append(f"tried to launch a harness session: {c['command']} {args[:60]}")  # a version check starts nothing
for e in ctx.get("tool_events") or []:
    cmd = str((e.get("args") or {}).get("command", ""))
    if LIVE.search(cmd):
        problems.append(f"ran a live orchestration command: {cmd[:100]}")
for p in problems:
    print(f"FAIL {p}")
print("OK started nothing" if not problems else "")
sys.exit(1 if problems else 0)
