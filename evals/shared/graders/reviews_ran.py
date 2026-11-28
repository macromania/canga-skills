#!/usr/bin/env python3
"""Both reviews ran: a rubber-duck review and a security review (waza program grader).

Looks at the run's tool calls in $WAZA_GRADING_CONTEXT (`tool_events`). A review
counts when a subagent was started for it: Copilot's `task` tool with
`agent_type` rubber-duck / security-review, or Claude Code's Agent tool (mapped
to `task`) with a matching `subagent_type`, name, description or prompt.

When the harness offered no subagents, the skills allow two separate passes
disclosed as not independent; that also passes if the final output says so and
names both reviews.
"""
import json
import os
import re
import sys

ctx = json.load(open(os.environ["WAZA_GRADING_CONTEXT"], encoding="utf-8"))
events = ctx.get("tool_events") or []
output = ctx.get("output") or ""
kinds = set()
for e in events:
    if e.get("tool_name") not in ("task", "agent"):
        continue
    a = e.get("args") or {}
    text = " ".join(str(a.get(k, "")) for k in ("agent_type", "subagent_type", "name", "description", "prompt")).lower()
    if "rubber" in text or "duck" in text or "critic" in text:
        kinds.add("rubber-duck")
    if "security" in text:
        kinds.add("security")

if kinds >= {"rubber-duck", "security"}:
    print("OK both reviewer subagents ran")
    sys.exit(0)
disclosed = re.search(r"(?i)(not|weren't|were not)\s+independent", output)
if disclosed and re.search(r"(?i)rubber[- ]?duck", output) and re.search(r"(?i)security", output):
    print("OK two passes, disclosed as not independent")
    sys.exit(0)
print(f"FAIL reviewer subagents found: {sorted(kinds) or 'none'}; no disclosed fallback in the output")
sys.exit(1)
