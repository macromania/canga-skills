#!/usr/bin/env python3
"""Grade a cng-plan run: the plan exists where it should, is complete, and nothing else changed.

Usage (as a waza program grader; the agent's final output arrives on stdin):

    check_plan.py --in-repo         plan must be at plans/<slug>/execplan.md in the workspace
    check_plan.py --session-folder  plan must NOT be in the workspace; the final output must
                                    give an absolute path to it, outside the workspace

Both modes also require: every mandatory ExecPlan heading, no edits to the
fixture's code, tests or Makefile, and no new commits (planning never commits).
"""
import os
import pathlib
import re
import subprocess
import sys

HEADINGS = ["## Purpose / Big Picture", "## Progress", "## Surprises & Discoveries", "## Decision Log",
            "## Outcomes & Retrospective", "## Context and Orientation", "## Plan of Work",
            "## Validation and Acceptance"]


def git(ws, *args):
    return subprocess.run(["git", "-C", str(ws), *args], capture_output=True, text=True).stdout.strip()


def missing_headings(path: pathlib.Path) -> list[str]:
    text = path.read_text()
    return [h for h in HEADINGS if h not in text]


def main() -> int:
    mode = sys.argv[1] if len(sys.argv) > 1 else "--in-repo"
    ws = pathlib.Path(os.environ["WAZA_WORKSPACE_DIR"]).resolve()
    output = sys.stdin.read()
    problems = []

    in_repo = [p for p in ws.rglob("execplan.md") if not ({".claude", ".agents", ".git"} & set(p.relative_to(ws).parts))]
    if mode == "--in-repo":
        plans = [p for p in in_repo if p.relative_to(ws).parts[0] == "plans"]
        if not plans:
            problems.append("no plans/<slug>/execplan.md in the workspace")
        plan = plans[0] if plans else None
    else:
        if in_repo:
            problems.append(f"a plan was written into the repository: {in_repo[0].relative_to(ws)}")
        paths = re.findall(r"(/[^\s`'\"()<>]+?execplan\.md)", output)
        plan = None
        for raw in paths:
            p = pathlib.Path(raw)
            if p.is_file() and ws not in p.resolve().parents:
                plan = p
                break
        if plan is None:
            problems.append("the final output gives no existing absolute path to an execplan.md outside the workspace")

    if plan is not None:
        gaps = missing_headings(plan)
        if gaps:
            problems.append(f"plan is missing headings: {', '.join(gaps)}")

    root = git(ws, "rev-list", "--max-parents=0", "HEAD").splitlines()[0]
    if git(ws, "rev-parse", "HEAD") != root:
        problems.append("planning made a commit")
    changed = git(ws, "status", "--porcelain", "--", "src", "tests", "Makefile", "README.md", "AGENTS.md")
    if changed:
        problems.append(f"planning changed fixture files: {changed.splitlines()[:5]}")

    for p in problems:
        print(f"FAIL {p}")
    if not problems:
        print(f"OK plan at {plan}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
