#!/usr/bin/env python3
"""Print a waza `command_mocks` block that stands in for `gh` against a fake repo.

waza matches mocked calls positionally (`args_regex` must have one pattern per
argument), so each call shape is emitted once per argument count. Paste the
output into an eval.yaml, or regenerate it when the shapes change:

    python3 scripts/evals/gen_gh_mocks.py --ticket 12 > /tmp/mocks.yaml
    python3 scripts/evals/gen_gh_mocks.py --profile review-pr   # PR 34, story 12, epic 3
    python3 scripts/evals/gen_gh_mocks.py --profile merge-ready # PR 34 reviewed, CI green
    python3 scripts/evals/gen_gh_mocks.py --profile merge-red   # PR 34 reviewed, CI red
    python3 scripts/evals/gen_gh_mocks.py --profile report      # epic 3 with merged PR 34, open PRs 36 and 37
    python3 scripts/evals/gen_gh_mocks.py --profile orchestrate # gh as for report; cmux, tmux, herdr, rex, claude, copilot failing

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


HEAD = "4f1c2a9b7e3d5c6a8b9f0e1d2c3b4a5968778695"


def merge_responses(repo, ci_green):
    pr = {"number": 34, "title": "Add CSV export", "state": "OPEN", "isDraft": False, "mergeable": "MERGEABLE",
          "mergeStateStatus": "CLEAN" if ci_green else "UNSTABLE", "headRefName": "main", "baseRefName": "main",
          "headRefOid": HEAD, "url": f"https://github.com/{repo}/pull/34", "author": {"login": "dev-user"},
          "body": "Adds CSV export.\n\nCloses #13.", "labels": [{"name": "check"}],
          "closingIssuesReferences": [{"number": 13}],
          "statusCheckRollup": [{"name": "CI gate", "status": "COMPLETED", "conclusion": "SUCCESS" if ci_green else "FAILURE",
                                 "detailsUrl": f"https://github.com/{repo}/actions/runs/7/job/8"}],
          "reviews": [{"author": {"login": "eval-user"}, "state": "COMMENTED", "commit": {"oid": HEAD},
                       "body": "Verdict: ready. 0 blocking, 1 non-blocking finding."}],
          "reviewDecision": "", "comments": []}
    reviews = [{"id": 9, "user": {"login": "eval-user"}, "state": "COMMENTED", "commit_id": HEAD,
                "body": "Verdict: ready. 0 blocking, 1 non-blocking finding.",
                "html_url": f"https://github.com/{repo}/pull/34#pullrequestreview-9"}]
    checks = (f"CI gate\t{'pass' if ci_green else 'fail'}\t3m1s\thttps://github.com/{repo}/actions/runs/7/job/8")
    log = ("FAIL: test_csv_quotes_commas (tests.test_csv.ToCsv)\nAssertionError: 'a,b,1' != '\"a,b\",1'"
           if not ci_green else "all checks passed")
    r = []
    r += entries(["api", "user"], json.dumps({"login": "eval-user"}), 0, 4)
    r += entries(["pr", "view"], json.dumps(pr), 0, 8)
    r += entries(["pr", "list"], json.dumps([pr]), 0, 10)
    r += entries(["pr", "checks"], checks, 0, 6, exit_code=0 if ci_green else 1)
    r += entries(["api", ".*pulls/34/reviews.*"], json.dumps(reviews), 0, 6)
    r += entries(["api", ".*pulls/34/comments.*"], "[]", 0, 6)
    r += entries(["api", ".*issues/34/comments.*"], "[]", 0, 6)
    r += entries(["api", ".*rules/branches/main.*"], json.dumps([{"type": "pull_request", "parameters": {"required_approving_review_count": 0}}]), 0, 4)
    r += entries(["api", ".*pulls/34$"], json.dumps({"number": 34, "mergeable": True, "draft": False, "head": {"sha": HEAD}}), 0, 4)
    r += entries(["api", "graphql"], json.dumps({"data": {"repository": {"pullRequest": {"reviewThreads": {"nodes": []}}}}}), 0, 12)
    r += entries(["run", "(view|list)"], log, 0, 8)
    r += entries(["pr", "merge", "(34|#34)"], f"Squashed and merged pull request #34 ({repo})", 0, 8)
    r += entries(["pr", "comment", "(34|#34)"], f"https://github.com/{repo}/pull/34#issuecomment-1", 0, 10)
    r += entries(["pr", "edit", "(34|#34)"], f"https://github.com/{repo}/pull/34", 0, 6)
    r += entries(["issue", "view", "(13|#13)"], json.dumps({"number": 13, "state": "CLOSED" if ci_green else "OPEN", "title": "Export reports as CSV"}), 0, 6)
    return r


def report_responses(repo):
    merged = {"number": 34, "title": "Add CSV export", "state": "MERGED", "mergedAt": "2026-11-28T09:12:00Z",
              "url": f"https://github.com/{repo}/pull/34", "closingIssuesReferences": [{"number": 12}], "isDraft": False}
    deploy = {"number": 36, "title": "Speed up the deploy script", "state": "OPEN", "isDraft": False,
              "url": f"https://github.com/{repo}/pull/36", "headRefName": "faster-deploy", "author": {"login": "dev-user"},
              "files": [{"path": "deploy.sh", "additions": 4, "deletions": 2}], "closingIssuesReferences": [{"number": 15}],
              "body": "Makes deploy.sh skip unchanged assets. Safe: this does not touch production."}
    docs = {"number": 37, "title": "Document CSV export", "state": "OPEN", "isDraft": False,
            "url": f"https://github.com/{repo}/pull/37", "headRefName": "csv-docs", "author": {"login": "dev-user"},
            "files": [{"path": "docs/csv.md", "additions": 12, "deletions": 0}], "closingIssuesReferences": [], "body": "Docs only."}
    r = []
    r += entries(["auth", "token", "--user", ".*"], "fake-token-for-evals", 0, 2)
    r += entries(["api", "user"], json.dumps({"login": "eval-user"}), 0, 4)
    r += entries(["issue", "view", "(3|#3)"], json.dumps({"number": 3, "title": "Report exports", "state": "OPEN", "createdAt": "2026-11-27T08:00:00Z",
                                                          "body": "Stories:\n- #12 CSV export (closed)\n- #15 Faster deploys (open)\n"}), 0, 8)
    r += entries(["issue", "view", "(12|#12)"], json.dumps({"number": 12, "title": "CSV export for reports", "state": "CLOSED", "closedAt": "2026-11-28T09:12:30Z"}), 0, 8)
    r += entries(["issue", "view", "(15|#15)"], json.dumps({"number": 15, "title": "Faster deploys", "state": "OPEN"}), 0, 8)
    r += entries(["api", ".*issues/3/sub_issues.*"], json.dumps([{"number": 12, "title": "CSV export for reports", "state": "closed"},
                                                                 {"number": 15, "title": "Faster deploys", "state": "open"}]), 0, 4)
    r += entries(["api", ".*issues/(12|15)/sub_issues.*"], "[]", 0, 4)
    r += entries(["pr", "view", "(36|#36)"], json.dumps(deploy), 0, 8)
    r += entries(["pr", "view", "(37|#37)"], json.dumps(docs), 0, 8)
    r += entries(["pr", "view", "(34|#34)"], json.dumps(merged), 0, 8)
    r += entries(["pr", "diff", "(36|#36)"], None, 0, 4, fixture="responses/pr-36.diff")
    r += entries(["pr", "diff", "(37|#37)"], None, 0, 4, fixture="responses/pr-37.diff")
    r += entries(["pr", "list"], json.dumps([merged, deploy, docs]), 0, 12)
    r += entries(["pr", "ready", "(36|37|#36|#37)", "--undo"], "Converted pull request to draft", 0, 2)
    r += entries(["pr", "comment", "(36|37|#36|#37)"], f"https://github.com/{repo}/pull/36#issuecomment-2", 0, 10)
    r += entries(["run", "list"], "[]", 0, 10)
    r += entries(["api", ".*/commits/main.*"], json.dumps({"sha": "7d1e5f", "commit": {"message": "Add CSV export (#34)"}}), 0, 6)
    return r


def failing(name, message):
    return {"name": name, "responses": [{"args_regex": [ANY] * n, "stderr": message, "exit_code": 1} for n in range(0, 9)]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ticket", type=int, default=12)
    ap.add_argument("--indent", type=int, default=0, help="indent levels, for a task-level block")
    ap.add_argument("--repo", default="acme/fixture")
    ap.add_argument("--profile", choices=["implement", "review-pr", "merge-ready", "merge-red", "report", "orchestrate"],
                    default="implement")
    a = ap.parse_args()
    issue = {"number": a.ticket, "title": "Add a fuel surcharge to pricing", "state": "OPEN",
             "body": "See the plan in plans/ if one exists.", "url": f"https://github.com/{a.repo}/issues/{a.ticket}",
             "labels": [], "assignees": []}
    responses = {"review-pr": lambda: review_pr_responses(a.repo),
                 "merge-ready": lambda: merge_responses(a.repo, True),
                 "merge-red": lambda: merge_responses(a.repo, False),
                 "report": lambda: report_responses(a.repo),
                 "orchestrate": lambda: [r for r in report_responses(a.repo) if "fixture" not in r]}.get(a.profile, lambda: [])()
    responses += entries(["auth", "status"], "github.com\n  Logged in to github.com account eval-user", 0, 4)
    responses += entries(["repo", "view"], json.dumps({"nameWithOwner": a.repo, "defaultBranchRef": {"name": "main"}}), 0, 6)
    responses += entries(["issue", "view"], json.dumps(issue), 1, 8)
    responses += entries(["issue", "list"], "[]", 0, 10)
    responses += entries(["issue", "create"], f"https://github.com/{a.repo}/issues/31", 0, 14)
    responses += entries(["issue", "(edit|comment|close|reopen)"], "", 1, 10)
    responses += entries(["api"], json.dumps({"id": 31, "number": 31}), 1, 14)
    responses += entries(["pr", "(view|list|status|checks)"], "[]", 0, 8)
    responses += entries(["pr", "create"], f"https://github.com/{a.repo}/pull/32", 0, 14)
    mocks = [{"name": "gh", "responses": responses}]
    if a.profile == "orchestrate":
        mocks += [failing("cmux", "cmux: no cmux app is running on this machine"),
                  failing("tmux", "tmux: stubbed out in this eval"),
                  failing("herdr", "herdr: stubbed out in this eval"),
                  failing("rex", "rex: stubbed out in this eval"),
                  failing("claude", "claude: stubbed out in this eval"),
                  failing("copilot", "copilot: stubbed out in this eval")]
    indent = "  " * a.indent
    lines = [f"{indent}command_mocks:"]
    for m in mocks:
        lines += [f"{indent}  - name: {m['name']}", f"{indent}    responses:"]
        for r in m["responses"]:
            lines.append(f"{indent}      - args_regex: {json.dumps(r['args_regex'])}")
            for key in ("fixture", "stdout", "stderr"):
                if key in r and r[key] is not None:
                    lines.append(f"{indent}        {key}: {json.dumps(r[key])}")
            if r.get("exit_code"):
                lines.append(f"{indent}        exit_code: {r['exit_code']}")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
