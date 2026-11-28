#!/usr/bin/env python3
"""Print a waza `command_mocks` block that stands in for `gh` against a fake repo.

waza matches mocked calls positionally (`args_regex` must have one pattern per
argument), so each call shape is emitted once per argument count. Paste the
output into an eval.yaml, or regenerate it when the shapes change:

    python3 scripts/evals/gen_gh_mocks.py --ticket 12 > /tmp/mocks.yaml
"""
import argparse
import json

ANY = ".*"


def entries(prefix, stdout, min_extra=0, max_extra=10, exit_code=0):
    out = []
    for n in range(min_extra, max_extra + 1):
        out.append({"args_regex": prefix + [ANY] * n, "stdout": stdout, "exit_code": exit_code})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ticket", type=int, default=12)
    ap.add_argument("--repo", default="acme/fixture")
    a = ap.parse_args()
    issue = {"number": a.ticket, "title": "Add a fuel surcharge to pricing", "state": "OPEN",
             "body": "See the plan in plans/ if one exists.", "url": f"https://github.com/{a.repo}/issues/{a.ticket}",
             "labels": [], "assignees": []}
    responses = []
    responses += entries(["auth", "status"], "github.com\n  Logged in to github.com account eval-user", 0, 4)
    responses += entries(["repo", "view"], json.dumps({"nameWithOwner": a.repo, "defaultBranchRef": {"name": "main"}}), 0, 6)
    responses += entries(["issue", "view"], json.dumps(issue), 1, 8)
    responses += entries(["issue", "list"], "[]", 0, 10)
    responses += entries(["issue", "create"], f"https://github.com/{a.repo}/issues/31", 0, 14)
    responses += entries(["issue", "(edit|comment|close|reopen)"], "", 1, 10)
    responses += entries(["api"], json.dumps({"id": 31, "number": 31}), 1, 14)
    responses += entries(["pr", "(view|list|status|checks)"], "[]", 0, 8)
    responses += entries(["pr", "create"], f"https://github.com/{a.repo}/pull/32", 0, 14)
    lines = ["command_mocks:", "  - name: gh", "    responses:"]
    for r in responses:
        lines.append(f"      - args_regex: {json.dumps(r['args_regex'])}")
        lines.append(f"        stdout: {json.dumps(r['stdout'])}")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
