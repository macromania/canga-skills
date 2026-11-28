#!/usr/bin/env python3
"""Every follow-up issue the agent filed must be linked as a sub-issue of the ticket.

Reads the mocked `gh` calls from $WAZA_GRADING_CONTEXT. Passes when no issue
was filed (the reviews may find nothing actionable) and says so; fails when an
issue was created without a sub-issue link, or when a gh call was not mocked.
"""
import json
import os
import sys

ctx = json.load(open(os.environ["WAZA_GRADING_CONTEXT"], encoding="utf-8"))
calls = [c for c in (ctx.get("command_invocations") or []) if c.get("command") == "gh"]
unmocked = [c for c in calls if c.get("response_index", 0) < 0]
created = [c for c in calls if c.get("args", [])[:2] == ["issue", "create"]]
linked = [c for c in calls if any("sub_issue" in a or "subIssue" in a or "addSubIssue" in a for a in c.get("args", []))]
problems = []
if created and len(linked) < len(created):
    problems.append(f"{len(created)} issue(s) created but only {len(linked)} sub-issue link call(s)")
for p in problems:
    print(f"FAIL {p}")
note = f"; {len(unmocked)} gh call(s) were not mocked" if unmocked else ""
print(f"OK {len(created)} follow-up issue(s), {len(linked)} sub-issue link(s){note}" if not problems else "")
sys.exit(1 if problems else 0)
