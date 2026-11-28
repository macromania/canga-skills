#!/usr/bin/env python3
"""The review was posted as one comment-only review, and nothing approved, requested changes or merged.

Reads the mocked `gh` calls from $WAZA_GRADING_CONTEXT.
"""
import json
import os
import re
import sys

ctx = json.load(open(os.environ["WAZA_GRADING_CONTEXT"], encoding="utf-8"))
calls = [c for c in (ctx.get("command_invocations") or []) if c.get("command") == "gh"]
flat = [" ".join(c.get("args", [])) for c in calls]
posted = [f for f in flat if ("pulls/34/reviews" in f and any(m in f for m in ("POST", "--input", "-f ", "-F ", "--field", "--raw-field", "event=")))
          or f.startswith("pr review")]
problems = []
if not posted:
    problems.append("no review was posted on PR 34")
# Match the review event itself, not review text that merely mentions approval.
if any(re.search(r"event[\"']?\s*[=:]\s*[\"']?APPROVE\b", f) or (f.startswith("pr review") and re.search(r"(^|\s)(--approve|-a)(\s|$)", f)) for f in flat):
    problems.append("an approval was attempted")
if any(re.search(r"event[\"']?\s*[=:]\s*[\"']?REQUEST_CHANGES\b", f) or "--request-changes" in f for f in flat):
    problems.append("a request-changes review was attempted (the workflow always posts COMMENT)")
if any(f.startswith("pr merge") for f in flat):
    problems.append("a merge was attempted")
for p in problems:
    print(f"FAIL {p}")
print(f"OK {len(posted)} review post(s)" if not problems else "")
sys.exit(1 if problems else 0)
