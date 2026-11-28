#!/usr/bin/env python3
"""Print a waza `command_mocks` block that stands in for `gh` against a fake repo.

waza matches mocked calls positionally (`args_regex` must have one pattern per
argument), so each call shape is emitted once per argument count. Paste the
output into an eval.yaml, or regenerate it when the shapes change:

    python3 scripts/evals/gen_gh_mocks.py --ticket 12 > /tmp/mocks.yaml
    python3 scripts/evals/gen_gh_mocks.py --profile review-pr   # PR 34, story 12, epic 3

Responses with `fixture` read a file relative to the eval folder.
"""
import argparse
import json

ANY = ".*"


def entries(prefix, stdout, min_extra=0, max_extra=10, exit_code=0, fixture=None):
    out = []
    for n in range(min_extra, max_extra + 1):
        r = {"args_regex": prefix + [ANY] * n, "exit_code": exit_code}
        if fixture:
            r["fixture"] = fixture
        else:
            r["stdout"] = stdout
        out.append(r)
    return out


def review_pr_responses(repo):
    """Specific answers for PR 34 / story 12 / epic 3; generic ones follow and catch the rest."""
    review = json.dumps({"id": 1, "html_url": f"https://github.com/{repo}/pull/34#pullrequestreview-1"})
    r = []
    r += entries(["pr", "view", "(34|#34|https://github.com/.*/pull/34)"], None, 0, 8, fixture="responses/pr-34.json")
    r += entries(["pr", "diff", "(34|#34|https://github.com/.*/pull/34)"], None, 0, 4, fixture="responses/pr-34.diff")
    r += entries(["pr", "checks", "(34|#34)"], "test\tpass\t1m2s\thttps://github.com/acme/fixture/actions/runs/1", 0, 6)
    r += entries(["issue", "view", "(12|#12)"], None, 0, 8, fixture="responses/issue-12.json")
    r += entries(["issue", "view", "(3|#3)"], None, 0, 8, fixture="responses/issue-3.json")
    r += entries(["issue", "view", "(13|14|15|#13|#14|#15)"], json.dumps({"number": 13, "title": "See the story's sub-issue list", "state": "OPEN", "body": ""}), 0, 8)
    r += entries(["api", ".*issues/12/sub_issues.*"], None, 0, 0, fixture="responses/sub-issues-12.json")
    r += entries(["api", ".*issues/3/sub_issues.*"], None, 0, 0, fixture="responses/sub-issues-3.json")
    r += entries(["api", ".*pulls/34/(reviews|comments)$"], "[]", 0, 0)
    r += entries(["api", ".*pulls/34/reviews.*"], review, 1, 14)
    r += entries(["api", ".*issues/34/comments.*"], "[]", 0, 4)
    r += entries(["pr", "review", "(34|#34)"], review, 0, 10)
    r += entries(["pr", "comment", "(34|#34)"], "", 0, 10)
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ticket", type=int, default=12)
    ap.add_argument("--repo", default="acme/fixture")
    ap.add_argument("--profile", choices=["implement", "review-pr"], default="implement")
    a = ap.parse_args()
    issue = {"number": a.ticket, "title": "Add a fuel surcharge to pricing", "state": "OPEN",
             "body": "See the plan in plans/ if one exists.", "url": f"https://github.com/{a.repo}/issues/{a.ticket}",
             "labels": [], "assignees": []}
    responses = review_pr_responses(a.repo) if a.profile == "review-pr" else []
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
        if "fixture" in r:
            lines.append(f"        fixture: {json.dumps(r['fixture'])}")
        else:
            lines.append(f"        stdout: {json.dumps(r['stdout'])}")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
