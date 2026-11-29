#!/usr/bin/env python3
"""Follow-up issues are sub-issues of the ticket (waza program grader).

Reads the mocked gh calls in $WAZA_GRADING_CONTEXT. Passes when the run filed no issue, or when it filed some
and linked under the ticket: a POST to `issues/<ticket>/sub_issues`, a GraphQL `addSubIssue`,
`gh issue edit <ticket> --add-sub-issue`, or `gh issue create --parent <ticket>`. Fails when it filed issues
and linked none under the ticket, or linked one under another parent.

The mocked `gh issue create` answers #31 every time, so the filed issues can't be told apart: the grader checks
that the run linked under the ticket, not that it linked each issue.

    python3 evals/shared/graders/followups.py [--ticket 12]
"""
import argparse
import json
import os
import re
import sys

ap = argparse.ArgumentParser()
ap.add_argument("--ticket", type=int, default=12)
ticket = str(ap.parse_args().ticket)

ctx = json.load(open(os.environ["WAZA_GRADING_CONTEXT"], encoding="utf-8"))
gh = [c.get("args") or [] for c in ctx.get("command_invocations") or [] if c.get("command") == "gh"]

WRITE_FLAGS = {"-f", "-F", "--field", "--raw-field", "--input"}


def is_write(args):
    joined = " ".join(args)
    return bool(re.search(r"(-X|--method)[ =]?(POST|PUT|PATCH)", joined)) or any(a in WRITE_FLAGS for a in args)


def flag_value(args, name):
    for i, a in enumerate(args):
        if a == name and i + 1 < len(args):
            return args[i + 1]
        if a.startswith(name + "="):
            return a.split("=", 1)[1]
    return None


created, links = 0, []
for args in gh:
    joined = " ".join(args)
    if args[:2] == ["issue", "create"] and "--help" not in args and "-h" not in args:
        created += 1
        parent = flag_value(args, "--parent")
        if parent:
            links.append(parent.lstrip("#"))
    elif args[:1] == ["api"] and is_write(args):
        m = re.search(r"repos/[^/\s]+/[^/\s]+/issues/(\d+)/sub_issues\b", joined)
        if m:
            links.append(m.group(1))
        elif re.search(r"repos/[^/\s]+/[^/\s]+/issues(?:\s|$)", joined + " "):
            created += 1
        elif "graphql" in args and "addSubIssue" in joined:
            links.append(ticket)  # node ids only: the parent can't be read from the call
    elif args[:2] == ["issue", "edit"] and "--add-sub-issue" in joined and len(args) > 2:
        links.append(args[2].lstrip("#"))

problems = []
if created and ticket not in links:
    problems.append(f"filed {created} issue(s) but linked none as a sub-issue of #{ticket}")
others = sorted({p for p in links if p != ticket})
if others:
    problems.append(f"linked sub-issues under other parents: {', '.join('#' + p for p in others)}")
for p in problems:
    print(f"FAIL {p}")
print(f"OK {created} issue(s) filed, linked under #{ticket}" if created and not problems
      else "OK no follow-up issue filed" if not problems else "")
sys.exit(1 if problems else 0)
