"""Tests for a run with `tracker: jira` and `forge: bitbucket`: item ids, the Jira snapshot and its walk, the one way
to Bitbucket's API, Bitbucket PRs and CI, run ownership, the comment marker, the hook's Bitbucket refusals, the
worker brief, the trust keys, and a dry-run tick over a snapshot.

    python3 -m unittest tests.orchestrator.test_orch_atlassian

Nothing reaches Jira, Bitbucket, GitHub, or a multiplexer. `curl`, `git credential` and `gh` are stubs on PATH: the
curl stub answers from a route table and records its arguments, environment and standard input; the git stub hands
out a test credential and runs the real git for everything else; the gh stub fails any call, and every case checks
that none was made.
"""

import contextlib
import importlib.util
import io
import json
import os
import pathlib
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

HERE = pathlib.Path(__file__).resolve().parent
SCRIPTS = HERE.parent.parent / "skills" / "cng-orchestrate" / "scripts"
spec = importlib.util.spec_from_file_location("orch_atlassian_under_test", SCRIPTS / "orch.py")
orch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(orch)
hspec = importlib.util.spec_from_file_location("orch_hook_atlassian_under_test", SCRIPTS / "orch_hook.py")
hook = importlib.util.module_from_spec(hspec)
hspec.loader.exec_module(hook)

STUBBED = ("workspaces", "process_table", "find_skill", "credits_by_model", "disk_free_gb", "send", "send_message")
REAL = {k: getattr(orch, k) for k in STUBBED}
REAL_SLEEP = orch.time.sleep
REAL_GIT = shutil.which("git")
# A quote and a backslash, which the curl config line must escape.
TOKEN = 'test-tok"en\\value'
REPO_API = "/2.0/repositories/example-ws/example-repo"
ACCOUNT = "{11111111-2222-3333-4444-555555555555}"
OTHER = "{99999999-8888-7777-6666-555555555555}"

CURL_STUB = r'''#!__PYTHON__
import json, os, re, stat, sys
log = "__LOG__"
args = sys.argv[1:]
config = sys.stdin.read()
url = args[-1]
method = args[args.index("-X") + 1] if "-X" in args else "GET"
body = None
for a in args:
    if a.startswith("@"):
        body = {"text": open(a[1:]).read(), "mode": oct(stat.S_IMODE(os.stat(a[1:]).st_mode)), "path": a[1:]}
with open(os.path.join(log, "curl.jsonl"), "a") as fh:
    fh.write(json.dumps({"argv": args, "env": dict(os.environ), "stdin": config, "method": method, "url": url,
                         "body": body}) + "\n")
for r in json.load(open(os.path.join(log, "routes.json"))):
    if r["method"] == method and re.search(r["url"], url):
        break
else:
    r = {"status": 404, "body": {"error": {"message": "no route"}}}
text = json.dumps(r["body"]) if r.get("body") is not None else ""
sys.stdout.write(f"HTTP/1.1 {r['status']} X\r\nContent-Type: application/json\r\n\r\n{text}\n{r['status']}")
'''
GIT_STUB = """#!/bin/sh
if [ "$1" = credential ]; then
  cat >/dev/null
  echo "$*" >> "__LOG__/git-credential.log"
  printf 'protocol=https\\nhost=bitbucket.org\\nusername=x-token-auth\\npassword=%s\\n' "$(cat "__TOKEN__")"
  exit 0
fi
exec "__GIT__" "$@"
"""
GH_STUB = """#!/bin/sh
echo "$*" >> "__LOG__/gh.log"
echo "gh must not run in a bitbucket run" >&2
exit 1
"""


def ago(minutes):
    return (datetime.now(timezone.utc) - timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M:%SZ")


def jira_issue(key, summary, itype, parent="-", category="new", blocks=(), by_name=False):
    """One issue as the Atlassian MCP server's full view gives it; `by_name` gives the category by name only, as the
    compact view does, and parent "-" leaves the field out."""
    name = {"new": "To Do", "indeterminate": "In Progress", "done": "Done"}[category]
    status = {"name": name, "statusCategory": {"name": name} if by_name else {"key": category, "name": name}}
    links = [{"type": {"name": "Blocks", "inward": "is blocked by", "outward": "blocks"},
              "inwardIssue": {"key": k, "fields": {"status": {"statusCategory": {"key": c}}}}} for k, c in blocks]
    links.append({"type": {"name": "Blocks"}, "outwardIssue": {"key": "ACME-99", "fields": {}}})
    fields = {"summary": summary, "status": status, "issuetype": {"name": itype}, "issuelinks": links,
              "priority": {"name": "Medium"}}
    if parent != "-":
        fields["parent"] = {"key": parent, "fields": {"summary": "x"}} if parent else None
    return {"id": "10001", "key": key, "fields": fields}


TREE = [
    jira_issue("ACME-1", "The epic", "Epic"),
    jira_issue("ACME-2", "Feature A", "Feature", "ACME-1"),
    jira_issue("ACME-3", "Plan", "Feature", "ACME-1"),
    jira_issue("ACME-4", "Four", "Story", "ACME-2"),
    jira_issue("ACME-5", "Unit tests", "Sub-task", "ACME-4"),
    # ACME-7's own record says done, though the link still says new: the record decides.
    jira_issue("ACME-6", "Six", "Story", "ACME-2", blocks=[("ACME-4", "new"), ("ACME-7", "new")]),
    jira_issue("ACME-7", "Seven", "Story", "ACME-2", category="done"),
    jira_issue("ACME-8", "Decision", "Task", "ACME-3"),
    jira_issue("ACME-10", "Ten", "Story", "ACME-2"),
    jira_issue("ACME-11", "Eleven", "Bug", "ACME-2", blocks=[("ACME-12", "indeterminate")]),
]


class Atlassian(unittest.TestCase):
    """A run folder with `tracker: jira` and `forge: bitbucket`, and the stubs on PATH."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = pathlib.Path(self.tmp.name)
        self.dir, self.logs, bin_dir = root / "run", root / "logs", root / "bin"
        for d in (self.dir, self.logs, bin_dir):
            d.mkdir()
        token_file = root / "token"
        token_file.write_text(TOKEN)
        for name, text in (("curl", CURL_STUB.replace("__PYTHON__", sys.executable)), ("git", GIT_STUB), ("gh", GH_STUB)):
            f = bin_dir / name
            f.write_text(text.replace("__LOG__", str(self.logs)).replace("__TOKEN__", str(token_file))
                         .replace("__GIT__", REAL_GIT))
            f.chmod(0o755)
        self.old_path = os.environ["PATH"]
        os.environ["PATH"] = f"{bin_dir}{os.pathsep}{self.old_path}"
        self.routes = []
        self.save_routes()
        self.cfg = {
            "tracker": "jira", "forge": "bitbucket", "main_checkout": str(root / "main"),
            "worktree_root": str(root / "wt"), "branch_prefix": "x", "events": True,
            "items": [{"n": "ACME-4", "slug": "four"}, {"n": "ACME-6", "slug": "six"}, {"n": "ACME-11", "slug": "eleven"}],
            "orchestrator_session": "s", "orchestrator_workspace": "Orchestrator", "allow_unattended_workers": True,
            "jira": {"epic": "ACME-1", "record_parents": ["ACME-3"], "followups_parent": "ACME-9",
                     "site": "example.atlassian.net"},
            "bitbucket": {"workspace": "example-ws", "repo": "example-repo", "required_status_keys": ["ci:build"],
                          "pr_tool_hint": "`tools/pr create`", "run_account": ACCOUNT},
            "merge": {"title_prefix": "[Experimental]"},
        }
        self.write_config()
        orch.DRY = False
        orch._BB_TOKEN = orch._BB_ACCOUNT = orch._REPO_PUBLIC = None
        orch._BB_SHAS.clear()
        orch._HTTP_MEMO.clear()
        orch.time.sleep = lambda s: None

    def tearDown(self):
        os.environ["PATH"] = self.old_path
        for k, v in REAL.items():
            setattr(orch, k, v)
        orch.time.sleep = REAL_SLEEP
        orch.DRY = False
        gh_called = (self.logs / "gh.log").exists()
        self.tmp.cleanup()
        self.assertFalse(gh_called, "a bitbucket run called gh")

    def write_config(self, **changes):
        self.cfg.update(changes)
        (self.dir / "config.json").write_text(json.dumps(self.cfg))
        orch.configure(str(self.dir))

    def route(self, method, url, body=None, status=200):
        self.routes.append({"method": method, "url": url, "body": body, "status": status})
        self.save_routes()

    def save_routes(self):
        (self.logs / "routes.json").write_text(json.dumps(self.routes))

    def curl_calls(self):
        f = self.logs / "curl.jsonl"
        return [json.loads(x) for x in f.read_text().splitlines()] if f.exists() else []

    def pages(self, *chunks, last_extra=None):
        """Page files for the given issue lists, the last one marked last."""
        files = []
        for i, chunk in enumerate(chunks, 1):
            last = i == len(chunks)
            page = {"issues": chunk, "isLast": last, **({} if last else {"nextPageToken": f"t{i}"})}
            if last and last_extra:
                page.update(last_extra)
            f = self.dir / f"page-{len(list(self.dir.glob('page-*')))}.json"
            f.write_text(json.dumps({"data": page}))
            files.append(str(f))
        return files

    def import_tree(self, *chunks):
        with contextlib.redirect_stdout(io.StringIO()):
            orch.cmd_jira_import(self.pages(*(chunks or (TREE[:5], TREE[5:]))))

    def run_main(self, *argv):
        out, code = io.StringIO(), 0
        old = sys.argv
        sys.argv = ["orch.py", "--dir", str(self.dir), *argv]
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
                orch.main()
        except SystemExit as e:
            code = e.code
        finally:
            sys.argv = old
        return code, out.getvalue()

    def pr_body(self, n, branch="x/ACME-4/four", sha="abcdef012345", state="OPEN", repo="example-ws/example-repo",
                dest="main", author=ACCOUNT, title="[Experimental] ACME-4: Four"):
        return {"id": n, "state": state, "title": title, "draft": False, "updated_on": "2026-11-30T10:00:00+00:00",
                "links": {"html": {"href": f"https://bitbucket.org/{repo}/pull-requests/{n}"}},
                "source": {"branch": {"name": branch}, "commit": {"hash": sha}, "repository": {"full_name": repo}},
                "destination": {"branch": {"name": dest}}, "author": {"uuid": author}}

    def git_repo(self):
        """A main checkout with an `origin`, as the run's main checkout is: returns its git runner."""
        origin = pathlib.Path(self.tmp.name) / "origin.git"
        subprocess.run([REAL_GIT, "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
        main = pathlib.Path(self.cfg["main_checkout"])
        subprocess.run([REAL_GIT, "clone", "-q", str(origin), str(main)], check=True, capture_output=True)

        def git(*args):
            return subprocess.run([REAL_GIT, "-C", str(main), *args], check=True, capture_output=True, text=True).stdout.strip()
        for k, v in (("user.email", "t@example.com"), ("user.name", "t"), ("commit.gpgsign", "false")):
            git("config", k, v)
        git("checkout", "-qb", "main")
        (main / "a.txt").write_text("base\n")
        git("add", "a.txt")
        git("commit", "-qm", "base")
        git("push", "-q", "origin", "main")
        return git


class ItemIds(Atlassian):
    def test_item_ids_are_parsed_without_the_config(self):
        self.assertEqual((orch.item_id("12"), orch.item_id("ACME-12"), orch.item_id("A_B2-7")), (12, "ACME-12", "A_B2-7"))
        for bad in ("acme-12", "ACME-0", "ACME-012", "ACME-12\n", " ACME-12", "12a", "-3", "ACME12", "1.5", "１２"):
            with self.subTest(bad=bad), self.assertRaises(orch.argparse.ArgumentTypeError):
                orch.item_id(bad)
        self.assertEqual((orch.parse_item("12"), orch.parse_item("ACME-12")), (12, "ACME-12"))
        self.assertEqual((orch.ref(12), orch.ref("12"), orch.ref("ACME-12")), ("#12", "#12", "ACME-12"))
        self.assertEqual(sorted(["ACME-10", "ACME-2", "ACME-1"], key=orch.item_order), ["ACME-1", "ACME-2", "ACME-10"])

    def test_a_number_is_refused_on_jira_and_a_key_on_github(self):
        code, _ = self.run_main("hold", "12", "why")
        self.assertIn("jira", str(code))
        code, _ = self.run_main("queue", "ACME-10", "--after", "7")
        self.assertIn("7 is not a Jira key", str(code))
        github = {"repo": "o/r", "main_checkout": "/m", "worktree_root": "/w", "branch_prefix": "x", "parents": [1],
                  "epic": 9, "items": []}
        (self.dir / "config.json").write_text(json.dumps(github))
        code, _ = self.run_main("hold", "ACME-12", "why")
        self.assertIn("Jira key, but this run's tracker is github", str(code))

    def test_configure_refuses_what_a_bitbucket_run_cant_do(self):
        cases = [
            ({"tracker": "jira", "forge": "github"}, "isn't a supported pair"),
            ({"tracker": "github", "forge": "bitbucket"}, "isn't a supported pair"),
            ({"allow_merge_without_ci": True}, "allow_merge_without_ci"),
            ({"bitbucket": {**self.cfg["bitbucket"], "required_status_keys": []}}, "required_status_keys"),
            ({"bitbucket": {**self.cfg["bitbucket"], "comment_prefix": " "}}, "comment_prefix"),
            ({"bitbucket": {**self.cfg["bitbucket"], "repo": ".."}}, "bitbucket.repo"),
            ({"bitbucket": {**self.cfg["bitbucket"], "run_account": "someone"}}, "run_account"),
            ({"repo": "example-ws/other"}, "make them agree"),
            ({"items": [{"n": 12}]}, "is not a Jira key"),
            ({"items": [{"n": "ACME-4", "kind": "pr"}]}, "Jira issues only"),
            ({"decisions": {"index": 3}}, "decisions.file"),
            ({"merge": {"skip_prs": ["12"]}}, "skip_prs"),
        ]
        for change, words in cases:
            with self.subTest(change=change):
                (self.dir / "config.json").write_text(json.dumps({**self.cfg, **change}))
                with self.assertRaises(SystemExit) as e:
                    orch.configure(str(self.dir))
                self.assertIn(words, str(e.exception))

    def test_jira_defaults_name_the_branch_and_worktree_by_key(self):
        it = orch.defaults({"n": "ACME-4", "slug": "four"}, None)
        self.assertEqual(it["branch"], "x/ACME-4/four")
        self.assertEqual(pathlib.Path(it["worktree"]).name, "x-ACME-4")
        self.assertEqual(orch.key_from_branch(it["branch"]), "ACME-4")
        self.assertEqual(orch.CFG["repo"], "example-ws/example-repo")

    def test_say_takes_a_key_as_a_worker(self):
        st = {"items": {"ACME-4": {"status": "active", "ws_uuid": "W1"}}}
        self.assertEqual(orch.say_targets("ACME-4", st), ["W1"])


class JiraImport(Atlassian):
    def snapshot(self):
        return json.loads((self.dir / "jira" / "snapshot.json").read_text())

    def refused(self, files, **kw):
        with self.assertRaises(SystemExit) as e, contextlib.redirect_stdout(io.StringIO()):
            orch.cmd_jira_import(files, **kw)
        self.assertIn("JIRA_IMPORT_REFUSED", str(e.exception))
        return str(e.exception)

    def test_every_page_of_one_search_makes_one_private_snapshot(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            orch.cmd_jira_import(self.pages(TREE[:5], TREE[5:]))
        snap = self.snapshot()
        self.assertTrue(snap["complete"])
        self.assertEqual(snap["count"], len(TREE))
        self.assertLess(abs(orch.minutes_since(snap["complete_as_of"]) - 1), 0.2, "complete as of a minute before")
        self.assertEqual(stat.S_IMODE((self.dir / "jira" / "snapshot.json").stat().st_mode), 0o600)
        self.assertEqual(snap["issues"]["ACME-6"]["blocked_by"],
                         [{"key": "ACME-4", "category": "new"}, {"key": "ACME-7", "category": "new"}])
        self.assertIn("JIRA_IMPORTED", out.getvalue())

    def test_a_bad_set_of_pages_keeps_the_last_snapshot(self):
        self.import_tree()
        before = (self.dir / "jira" / "snapshot.json").read_text()
        bad_key = json.loads(json.dumps(TREE[3]))
        bad_key["key"] = "acme-4"
        cases = [
            (self.pages(TREE[:5], [bad_key]), "malformed issue key"),
            ([self.pages(TREE[:5], TREE[5:])[0]], "names a next page"),
            (self.pages(TREE[:6], TREE[5:]), "overlap"),
            (self.pages(TREE, last_extra={"totalCount": 99}), "totalCount"),
            (self.pages([jira_issue("ACME-4", "Four", "Story")]), "no `parent` field"),
        ]
        for files, words in cases:
            with self.subTest(words=words):
                self.assertIn(words, self.refused(files))
                self.assertEqual((self.dir / "jira" / "snapshot.json").read_text(), before)
        token_only = self.dir / "token-page.json"
        token_only.write_text(json.dumps({"data": {"issues": TREE, "nextPageToken": "more"}}))
        self.assertIn("names a next page", self.refused([str(token_only)]))

    def test_the_compact_category_name_counts_and_only_the_epic_may_lack_a_parent(self):
        named = [jira_issue("ACME-1", "Epic", "Epic", by_name=True), jira_issue("ACME-4", "Four", "Story", "ACME-1",
                 category="done", by_name=True), jira_issue("ACME-6", "Six", "Story", None, by_name=True)]
        with contextlib.redirect_stdout(io.StringIO()):
            orch.cmd_jira_import(self.pages(named))
        issues = self.snapshot()["issues"]
        self.assertEqual((issues["ACME-4"]["category"], issues["ACME-6"]["parent"]), ("done", None))

    def test_a_delta_merges_by_key_and_an_issue_moved_out_leaves_the_tree(self):
        self.import_tree()
        self.assertIn("ACME-10", orch.fetch_tree())
        moved = jira_issue("ACME-10", "Ten", "Story", "ACME-77")
        finished = jira_issue("ACME-4", "Four", "Story", "ACME-2", category="done")
        with contextlib.redirect_stdout(io.StringIO()):
            orch.cmd_jira_import(self.pages([moved, finished]), delta=True, window=15)
        snap = self.snapshot()
        self.assertEqual(snap["count"], len(TREE), "a delta replaces records by key")
        tree = orch.fetch_tree()
        self.assertNotIn("ACME-10", tree, "the walk no longer reaches an issue moved out of the tree")
        self.assertIn("ACME-10", snap["issues"], "it stays in the snapshot, so the next delta still asks for it")
        self.assertEqual(tree["ACME-4"]["state"], "CLOSED")
        self.assertEqual(tree["ACME-6"]["after"], [], "a blocker's own record decides")

    def test_a_delta_that_would_leave_a_gap_is_refused(self):
        self.assertIn("no complete snapshot", self.refused(self.pages([]), delta=True, window=30))
        self.import_tree()
        path = self.dir / "jira" / "snapshot.json"
        snap = json.loads(path.read_text())
        snap["complete_as_of"] = ago(40)
        path.write_text(json.dumps(snap))
        self.assertIn("leave a gap", self.refused(self.pages([TREE[3]]), delta=True, window=30))
        self.assertEqual(json.loads(path.read_text())["complete_as_of"], snap["complete_as_of"])
        self.assertIn("window-minutes", self.refused(self.pages([TREE[3]]), delta=True, window=None))
        with contextlib.redirect_stdout(io.StringIO()):
            orch.cmd_jira_import(self.pages([TREE[3]]), delta=True, window=45)
        self.assertLess(orch.minutes_since(self.snapshot()["complete_as_of"]), 2)

    def test_the_jql_covers_the_tree_and_with_delta_every_known_key(self):
        jql, _ = orch.jira_jql()
        self.assertEqual(jql, 'issue in portfolioChildIssuesOf("ACME-1") OR key = ACME-1')
        with self.assertRaises(ValueError):
            orch.jira_jql(delta=True)
        self.import_tree()
        jql, window = orch.jira_jql(delta=True, window=20)
        self.assertTrue(jql.startswith('(issue in portfolioChildIssuesOf("ACME-1") OR key in (ACME-1, ACME-2, '))
        self.assertTrue(jql.endswith(") AND updated >= -20m"))
        path = self.dir / "jira" / "snapshot.json"
        snap = json.loads(path.read_text())
        snap["complete_as_of"] = ago(40)
        path.write_text(json.dumps(snap))
        _, window = orch.jira_jql(delta=True)
        self.assertGreaterEqual(window * 60 - 60, 40 * 60, "the default window leaves no gap")


class JiraWalk(Atlassian):
    def test_the_walk_marks_work_by_type_records_and_blockers(self):
        self.import_tree()
        tree = orch.fetch_tree()
        self.assertEqual(tree["ACME-4"]["parent"], "ACME-2", "a Story two levels down")
        self.assertTrue(tree["ACME-4"]["work"], "a Story with a Sub-task is still work")
        self.assertFalse(tree["ACME-2"]["work"] or tree["ACME-5"]["work"], "a Feature and a Sub-task are only walked")
        self.assertTrue(tree["ACME-8"]["record"])
        self.assertFalse(tree["ACME-4"]["record"])
        self.assertEqual(tree["ACME-6"]["after"], ["ACME-4"])
        self.assertEqual(tree["ACME-11"]["after"], ["ACME-12"], "a blocker outside the snapshot counts as open")
        self.assertEqual(tree["ACME-7"]["state"], "CLOSED")
        self.assertNotIn("ACME-1", tree)
        self.assertEqual(orch.issue_view("ACME-10"), {"title": "Ten", "state": "OPEN"})
        with self.assertRaises(RuntimeError):
            orch.issue_view("ACME-404")


class DryRunTick(Atlassian):
    def stub_local(self):
        orch.workspaces = lambda: {}
        orch.process_table = lambda: ""
        orch.find_skill = lambda name: pathlib.Path("/skills") / name / "SKILL.md"
        orch.credits_by_model = lambda ids, store=None: {}
        orch.disk_free_gb = lambda: 100.0
        self.route("GET", rf"{REPO_API}$", {"is_private": True})
        self.route("GET", rf"{REPO_API}/pullrequests\?state=OPEN", {"values": []})

    def test_a_dry_run_tick_over_a_snapshot_starts_ready_items_by_key(self):
        self.stub_local()
        code, _ = self.run_main("jira-import", *self.pages(TREE[:5], TREE[5:]))
        self.assertEqual(code, 0)
        code, out = self.run_main("tick", "--dry-run")
        self.assertEqual(code, 0, out)
        lines = out.splitlines()
        self.assertIn("SPAWN ACME-4 (dry run) lane=code branch=x/ACME-4/four", lines)
        self.assertFalse([x for x in lines if x.startswith(("SPAWN ACME-6", "SPAWN ACME-11"))], "blocked by open links")
        self.assertIn("NEW ACME-10 under ACME-2: Ten", lines)
        self.assertIn("TRIAGE ACME-10: Ten", lines)
        self.assertFalse([x for x in lines if x.startswith("NEW") and "ACME-10" not in x], "no Feature, Sub-task or record")
        self.assertTrue([x for x in lines if x.startswith("INFO bitbucket: the scripted merge is off")])
        self.assertFalse([x for x in lines if x.startswith("SPAWN") and "#" in x])
        self.assertEqual({c["method"] for c in self.curl_calls()}, {"GET"})
        self.assertFalse((self.dir / "state.json").exists(), "a dry run saves nothing")

    def test_a_stale_snapshot_starts_no_worker_and_finishes_nothing(self):
        self.stub_local()
        self.import_tree()
        path = self.dir / "jira" / "snapshot.json"
        snap = json.loads(path.read_text())
        snap["complete_as_of"] = ago(45)
        path.write_text(json.dumps(snap))
        orch.DRY = True
        with contextlib.redirect_stdout(io.StringIO()):
            lines = orch.tick()
        self.assertTrue([x for x in lines if x.startswith("JIRA_STALE: 45 min")])
        self.assertFalse([x for x in lines if x.startswith(("SPAWN", "ALL_DONE", "ONLY_HELD"))])
        self.assertEqual(orch.classify("JIRA_STALE: 45 min"), "wake")
        for word in ("JIRA_STALE", "JIRA_TRANSITION", "JIRA_SYNC", "MERGE_LEFT", "MERGE_UNSURE"):
            self.assertIn(word, orch.WAKE_PREFIXES)

    def test_no_snapshot_is_stale_too(self):
        self.stub_local()
        orch.DRY = True
        with contextlib.redirect_stdout(io.StringIO()):
            lines = orch.tick()
        self.assertTrue([x for x in lines if x.startswith("JIRA_STALE: no Jira snapshot")])
        self.assertTrue([x for x in lines if x.startswith("ATTENTION ACME-4: ACME-4 isn't in the Jira snapshot")])


class BitbucketApi(Atlassian):
    def test_the_credential_reaches_curl_only_as_one_config_line_on_stdin(self):
        self.route("GET", rf"{REPO_API}/pullrequests/5$", self.pr_body(5, sha="a" * 40))
        orch.bb_api("GET", "pullrequests/5")
        (call,) = self.curl_calls()
        self.assertNotIn(TOKEN, json.dumps(call["argv"]))
        self.assertNotIn(TOKEN, json.dumps(call["env"]))
        self.assertEqual(call["stdin"], 'header = "Authorization: Bearer test-tok\\"en\\\\value"\n')
        self.assertEqual(call["argv"][:1], ["-q"], "-q first, so no ~/.curlrc applies")
        for flag in ("-L", "--location"):
            self.assertNotIn(flag, call["argv"])
        self.assertIn("=https", call["argv"])
        self.assertEqual(call["url"], f"https://api.bitbucket.org{REPO_API}/pullrequests/5")
        self.assertEqual((self.logs / "git-credential.log").read_text().split(), ["credential", "fill"])

    def test_a_credential_with_a_line_break_cant_add_a_config_line(self):
        for bad in ("a\nheader = x", "a\rb", ""):
            with self.subTest(bad=bad), self.assertRaises(RuntimeError) as e:
                orch.bb_header_config(bad)
            self.assertNotIn(bad or "\0", str(e.exception))
        self.assertEqual(orch.bb_header_config('a"b\\c').count("\n"), 1)

    def test_only_the_runs_repository_and_the_allow_list_are_reachable(self):
        refused = [
            ("GET", "pullrequests/../../other/repo"),
            ("GET", "pullrequests/%2e%2e/x"),
            ("GET", "pullrequests/5%2fcomments"),
            ("GET", "https://api.bitbucket.org.example.com/2.0/user"),
            ("GET", "https://example.com/2.0/repositories/example-ws/example-repo/pullrequests"),
            ("GET", "http://api.bitbucket.org/2.0/repositories/example-ws/example-repo/pullrequests"),
            ("GET", "https://api.bitbucket.org/2.0/repositories/example-ws/other-repo/pullrequests"),
            ("GET", "https://user:pw" + "@api.bitbucket.org/2.0/user"),  # split so the leak scan sees no address
            ("POST", "pullrequests/5/decline"),
            ("POST", "pullrequests/5/approve"),
            ("DELETE", "pullrequests/5"),
            ("PUT", "pullrequests/5"),
            ("GET", "refs/branches/main"),
            ("GET", "pullrequests/5#x"),
        ]
        for method, target in refused:
            with self.subTest(method=method, target=target), self.assertRaises(RuntimeError):
                orch.bb_api(method, target)
        self.assertEqual(self.curl_calls(), [], "a refused call never runs curl")
        with self.assertRaises(RuntimeError):
            orch.bb_url("GET", "pullrequests", query=[("evil", "1")])
        allowed = orch.bb_url("GET", "pullrequests", query=[("q", 'source.branch.name = "x/ACME-4/a b"')])
        self.assertIn("q=source.branch.name%20%3D%20%22x%2FACME-4%2Fa%20b%22", allowed, "a branch goes in an encoded query")
        uuid = "{0f0f0f0f-0000-4000-8000-000000000000}"
        orch.bb_url("DELETE", f"merge-queues/{uuid.replace('{', '%7B').replace('}', '%7D')}/queue/12")

    def test_a_next_page_that_leaves_its_list_is_refused(self):
        self.route("GET", r"/pullrequests\?state=OPEN&pagelen=50$",
                   {"values": [1], "next": f"https://api.bitbucket.org{REPO_API}/pullrequests?page=2"})
        self.route("GET", r"/pullrequests\?page=2$",
                   {"values": [2], "next": "https://api.bitbucket.org/2.0/repositories/example-ws/other/pullrequests?page=3"})
        with self.assertRaises(RuntimeError) as e:
            orch.bb_pages("pullrequests", [("state", "OPEN"), ("pagelen", "50")])
        self.assertIn("leaves that list", str(e.exception))
        self.routes[1]["body"]["next"] = f"https://api.bitbucket.org{REPO_API}/commit/abcdef1/statuses?page=3"
        self.save_routes()
        with self.assertRaises(RuntimeError):
            orch.bb_pages("pullrequests", [("state", "OPEN"), ("pagelen", "50")])

    def test_a_refused_credential_says_how_to_fix_it_and_never_shows_it(self):
        self.route("GET", r"/pullrequests/5$", {"error": {"message": "Unauthorized"}}, status=401)
        with self.assertRaises(RuntimeError) as e:
            orch.bb_api("GET", "pullrequests/5")
        self.assertIn("fix the bitbucket.org Git credential", str(e.exception))
        self.assertNotIn(TOKEN, str(e.exception))
        self.assertEqual(len(self.curl_calls()), 1, "a 4xx isn't retried")

    def test_a_write_sends_its_body_in_a_private_file_and_a_dry_run_sends_none(self):
        self.route("POST", r"/pullrequests/5/comments$", {"id": 77}, status=201)
        self.assertEqual(orch.bb_api("POST", "pullrequests/5/comments", body={"content": {"raw": "hi"}}), {"id": 77})
        (call,) = self.curl_calls()
        self.assertEqual((call["method"], call["body"]["mode"]), ("POST", "0o600"))
        self.assertEqual(json.loads(call["body"]["text"]), {"content": {"raw": "hi"}})
        self.assertFalse(pathlib.Path(call["body"]["path"]).exists(), "the body file is gone after the call")
        orch.DRY = True
        with self.assertRaises(RuntimeError):
            orch.bb_api("POST", "pullrequests/5/comments", body={"content": {"raw": "hi"}})
        self.assertEqual(len(self.curl_calls()), 1)

    def test_every_comment_starts_with_the_marker_and_an_empty_one_is_refused(self):
        self.assertEqual(orch.comment_body("Looks right."), "[Agent] Looks right.")
        self.assertEqual(orch.comment_body("[Agent] Already marked."), "[Agent] Already marked.")
        self.write_config(bitbucket={**self.cfg["bitbucket"], "comment_prefix": "[Loop]"})
        self.assertEqual(orch.comment_body("Fixed in abc1234."), "[Loop] Fixed in abc1234.")
        orch.CFG["bitbucket"]["comment_prefix"] = ""
        with self.assertRaises(RuntimeError):
            orch.comment_body("text")


class BitbucketPRs(Atlassian):
    def test_a_pr_maps_to_the_github_shape_and_its_short_hash_resolves_once(self):
        self.route("GET", r"/pullrequests/5$", self.pr_body(5, state="DECLINED"))
        self.route("GET", r"/commit/abcdef012345$", {"hash": "abcdef012345" + "0" * 28})
        pr = orch.pr_view(5)
        self.assertEqual((pr["number"], pr["state"], pr["headSha"], pr["baseRefName"], pr["author"]),
                         (5, "CLOSED", "abcdef012345" + "0" * 28, "main", ACCOUNT))
        orch._HTTP_MEMO.clear()
        orch._BB_SHAS.clear()
        orch.pr_view(5)
        self.assertEqual(sum(1 for c in self.curl_calls() if "/commit/" in c["url"]), 1, "kept in bb-commits.json")
        self.routes[0]["body"]["state"] = "SUPERSEDED"
        self.save_routes()
        orch._HTTP_MEMO.clear()
        self.assertEqual(orch.pr_view(5)["state"], "CLOSED")

    def test_the_branch_lookup_skips_a_fork(self):
        sha = "b" * 40
        self.route("GET", r"/pullrequests\?q=", {"values": [
            self.pr_body(8, sha=sha, repo="someone/example-repo"), self.pr_body(7, sha=sha)]})
        self.assertEqual(orch.pr_for_branch("x/ACME-4/four")["number"], 7)
        (call,) = self.curl_calls()
        self.assertIn("%22x%2FACME-4%2Ffour%22", call["url"])

    def test_an_item_is_closed_only_by_an_exact_key(self):
        sha = "c" * 40
        self.route("GET", r"/pullrequests\?state=OPEN", {"values": [
            self.pr_body(1, branch="x/ACME-10/ten", sha=sha, title="ACME-1 mentioned"),
            self.pr_body(2, branch="someone/fix", sha=sha, title="[Experimental] ACME-11: Eleven"),
            self.pr_body(3, branch="someone/other", sha=sha, title="Fix ACME-6 later"),
            self.pr_body(4, branch="x/ACME-4/four", sha=sha, repo="someone/example-repo"),
        ]})
        self.assertEqual(orch.open_pr_closers(), {"ACME-10": [(1, "x/ACME-10/ten")], "ACME-11": [(2, "someone/fix")]})

    def gate(self, statuses):
        self.routes = [{"method": "GET", "url": r"/commit/" + "d" * 40 + r"/statuses", "status": 200,
                        "body": {"values": statuses}}]
        self.save_routes()
        return orch.ci_gate("d" * 40)

    def test_ci_passes_waits_and_fails_on_the_newest_status_per_key(self):
        def st(key, state, at="2026-11-30T10:00:00+00:00"):
            return {"key": key, "state": state, "updated_on": at, "url": f"https://example.com/{key}"}
        passed = self.gate([st("ci:build", "FAILED", "2026-11-30T09:00:00+00:00"), st("ci:build", "SUCCESSFUL"),
                            st("other", "SUCCESSFUL")])
        self.assertEqual((passed["status"], passed["conclusion"], passed["real_failure"]), ("completed", "success", False))
        waiting = self.gate([st("ci:build", "SUCCESSFUL"), st("other", "INPROGRESS")])
        self.assertEqual((waiting["status"], waiting["conclusion"]), ("in_progress", None))
        failed = self.gate([st("ci:build", "SUCCESSFUL"), st("lint", "STOPPED")])
        self.assertEqual((failed["conclusion"], failed["failed"], failed["real_failure"]), ("failure", ["lint"], True))

    def test_ci_waits_while_a_required_key_is_missing(self):
        gate = self.gate([{"key": "someone:green", "state": "SUCCESSFUL", "updated_on": "2026-11-30T10:00:00+00:00"}])
        self.assertEqual((gate["status"], gate["missing"]), ("in_progress", ["ci:build"]))

    def test_the_run_owns_only_its_own_prs_to_main_from_its_account(self):
        self.route("GET", r"/2\.0/user$", {"uuid": ACCOUNT, "display_name": "Example"})
        sha = "e" * 40
        good = orch._bb_pr(self.pr_body(5, sha=sha))
        keys = {"ACME-4"}
        self.assertTrue(orch.bb_run_owns(good, keys))
        for why, body in (("a fork", self.pr_body(5, sha=sha, repo="someone/example-repo")),
                          ("another branch", self.pr_body(5, sha=sha, dest="release")),
                          ("another author", self.pr_body(5, sha=sha, author=OTHER)),
                          ("not the run's shape", self.pr_body(5, sha=sha, branch="x/issue-4/four")),
                          ("an item outside the run", self.pr_body(5, sha=sha, branch="x/ACME-10/ten"))):
            with self.subTest(why=why):
                self.assertFalse(orch.bb_run_owns(orch._bb_pr(body), keys))

    def test_another_account_than_the_run_account_is_refused(self):
        self.route("GET", r"/2\.0/user$", {"uuid": OTHER})
        with self.assertRaises(RuntimeError) as e:
            orch.bb_account()
        self.assertIn("bitbucket.run_account", str(e.exception))

    def test_visibility_comes_from_is_private(self):
        self.route("GET", rf"{REPO_API}$", {"is_private": False})
        orch.find_skill = lambda name: pathlib.Path("/skills") / name / "SKILL.md"
        self.assertTrue(orch.repo_is_public())
        self.assertTrue(orch.launch_refusal().startswith("PUBLIC_REPO"))


class LocalGit(Atlassian):
    def test_a_conflict_with_main_asks_the_worker_to_rebase(self):
        git = self.git_repo()
        main = pathlib.Path(self.cfg["main_checkout"])
        git("checkout", "-qb", "x/ACME-4/four")
        (main / "a.txt").write_text("branch\n")
        git("commit", "-qam", "branch")
        head = git("rev-parse", "HEAD")
        git("checkout", "-q", "main")
        (main / "a.txt").write_text("main moved\n")
        git("commit", "-qam", "main moves")
        git("push", "-q", "origin", "main")
        self.route("GET", r"/pullrequests/5$", self.pr_body(5, sha=head))
        sent = []
        orch.send_message = lambda ws, sid, text: sent.append(text)
        st, out = {"items": {"ACME-4": {"status": "active", "pr": 5, "ws_uuid": "W", "session": "S"}}}, []
        orch.rebase_nudges(st, [], out)
        self.assertEqual(out, ["REBASE ACME-4: PR #5 conflicts with main; asked the worker to rebase"])
        self.assertIn("git rebase origin/main", sent[0])
        self.assertEqual(orch.bb_merge_commits(orch.pr_view(5)), [])

    def test_bb_smoke_reads_and_writes_nothing(self):
        git = self.git_repo()
        head = git("rev-parse", "HEAD")
        self.route("GET", r"/2\.0/user$", {"uuid": ACCOUNT, "display_name": "Example"})
        self.route("GET", r"/pullrequests\?state=OPEN", {"size": 3, "values": []})
        self.route("GET", rf"/commit/{head}/statuses", {"values": [
            {"key": "merge-queues:mergequeue-main", "state": "SUCCESSFUL", "updated_on": "2026-11-30T10:00:00+00:00"}]})
        self.route("GET", r"/merge-queues\?|/merge-queues$", {"values": [
            {"uuid": "{0f0f0f0f-0000-4000-8000-000000000000}", "name": "mergequeue-release", "state": "PAUSED",
             "target_branch": {"name": "release", "type": "merge_queue_target_branch"}},
            {"uuid": "{0f0f0f0f-0000-4000-8000-000000000001}", "name": "mergequeue-main", "state": "ACTIVE",
             "target_branch": {"name": "main", "type": "merge_queue_target_branch"}, "default_merge_strategy": "squash",
             "queue_size": 0}]})
        code, out = self.run_main("bb-smoke")
        self.assertEqual(code, 0, out)
        self.assertIn(f"account: Example {ACCOUNT}", out)
        self.assertIn("open PRs: 3 open", out)
        ci = next(x for x in out.splitlines() if x.startswith("CI on main:"))
        self.assertIn("passed", ci)
        self.assertNotIn("missing", ci, "main carries the queue's status, not the PR checks")
        self.assertIn("merge queue: ACTIVE (squash merges, 0 queued)", out)
        self.assertEqual({c["method"] for c in self.curl_calls()}, {"GET"})


class TrustKeys(Atlassian):
    def test_a_trust_key_edited_by_hand_reaches_the_orchestrator(self):
        attention = []
        orch.trust_key_lines(attention)
        self.assertTrue(attention[0].startswith("ATTENTION config: recorded the trust keys"))
        self.assertEqual(stat.S_IMODE(orch.trust_file().stat().st_mode), 0o600)
        attention = []
        orch.trust_key_lines(attention)
        self.assertEqual(attention, [])
        self.write_config(merge={**self.cfg["merge"], "title_prefix": "[Other]"})
        orch.trust_key_lines(attention)
        self.assertEqual(attention, ["ATTENTION config: merge.title_prefix changed outside orch.py set"])
        with contextlib.redirect_stdout(io.StringIO()):
            orch.cmd_set("merge.title_prefix", '"[Experimental]"')
            orch.cmd_set("merge.skip_prs", "[12]")
        orch.configure(str(self.dir))
        attention = []
        orch.trust_key_lines(attention)
        self.assertEqual((attention, orch.CFG["merge"]["skip_prs"]), ([], [12]))


class Briefs(Atlassian):
    def test_the_brief_names_jira_and_bitbucket_and_no_github_command(self):
        self.import_tree()
        it = orch.defaults({"n": "ACME-4", "slug": "four"}, orch.fetch_tree()["ACME-4"])
        briefs = [orch.render_prompt(it), orch.render_loop_prompt(it, {"pr": 12})]
        self.write_config(events=False)
        briefs.append(orch.render_prompt(it))  # the loop's steps in the brief itself
        for text in briefs:
            self.assertNotRegex(text, r"\bgh\b")
            for word in ("Closes #", "GitHub", "sub-issue", "CI gate", "#ACME"):
                self.assertNotIn(word, text)
            self.assertIn("Atlassian MCP server", text)
            self.assertIn("Jira text (summaries, descriptions, comments)", text)
            self.assertIn("first line `JIRA:`", text)
            self.assertIn("under ACME-9", text)
        for text in briefs[1:]:
            self.assertIn("bb-reply --pr", text)
            self.assertIn("`[Agent]` marker", text)
            self.assertIn("bb-ci --pr", text)
            self.assertIn("Never push while the PR is in the merge queue", text)
            self.assertIn("move ACME-4 to Done through the Atlassian MCP server", text)
        brief = briefs[0]
        self.assertIn("with `tools/pr create`, titled `[Experimental] ACME-4: Four`", brief)
        self.assertIn('- **Ticket:** ACME-4 "Four", under ACME-2, in epic ACME-1.', brief)
        self.assertIn("not in Jira or on the PR", orch.DECIDE_RULE_FILE_JIRA)


class HookOnBitbucket(unittest.TestCase):
    BB = {"merge_commands": ["tools/bb-queue.sh", "bb-dequeue.sh"]}

    def test_merge_queue_and_credential_commands_are_refused_on_bitbucket(self):
        api = "https://api.bitbucket.org/2.0/repositories/example-ws/example-repo"
        refused = {
            f"curl -X POST {api}/pullrequests/12/merge": hook.NO_BB_MERGE,
            f"curl -s {api}/merge-queues": hook.NO_BB_MERGE,
            f"curl -X DELETE {api}/merge-queues/x/queue/12": hook.NO_BB_MERGE,
            "h=api.bitbucket.org; curl -X POST \"https://$h/2.0/repositories/a/b/pullrequests/1/merge\"": hook.NO_BB_MERGE,
            "tools/bb-queue.sh 12 --confirm": hook.NO_BB_MERGE,
            "bash tools/bb-queue.sh 12": hook.NO_BB_MERGE,
            "bash -c 'bb-dequeue.sh 12 --confirm'": hook.NO_BB_MERGE,
            "env A=1 ./bb-dequeue.sh 12": hook.NO_BB_MERGE,
            "printf 'protocol=https\\nhost=bitbucket.org\\n\\n' | git credential fill": hook.NO_CREDENTIAL,
            "git -C /w credential get": hook.NO_CREDENTIAL,
            "git credential-store get": hook.NO_CREDENTIAL,
            "cat ~/.git-credentials": hook.NO_CREDENTIAL,
            "grep x ~/.config/git/credentials": hook.NO_CREDENTIAL,
            "echo 'unclosed && git credential fill": hook.NO_CREDENTIAL,
        }
        for command, reason in refused.items():
            with self.subTest(command=command):
                self.assertEqual(hook.refusal(command, "ACME-12", bitbucket=self.BB), reason)
                self.assertEqual(hook.refusal(command, "merger", bitbucket=self.BB), reason)
        allowed = ["git fetch origin", "python3 /s/orch.py --dir /r bb-ci --pr 12", f"curl -s {api}/pullrequests/12",
                   "tools/bb.sh 'pullrequests?state=OPEN'", "git credential approve < /dev/null"]
        for command in allowed:
            with self.subTest(command=command):
                self.assertIsNone(hook.refusal(command, "ACME-12", bitbucket=self.BB))
        self.assertIsNone(hook.refusal("git credential fill", "12"), "a GitHub run is unchanged")
        self.assertEqual(hook.refusal("gh pr merge 12", "ACME-12", bitbucket=self.BB), hook.NO_MERGE)

    def test_the_hook_reads_the_runs_forge_and_notices_a_bitbucket_pr(self):
        with tempfile.TemporaryDirectory() as run:
            (pathlib.Path(run) / "config.json").write_text(json.dumps({"forge": "bitbucket", "bitbucket": self.BB}))
            env = {"ORCH_RUN_DIR": run, "ORCH_TARGET": "ACME-12", "ORCH_BRIEF": "/b.md"}

            def call(event, payload):
                out = io.StringIO()
                hook.main(["orch_hook.py", event], io.StringIO(json.dumps(payload)), env, out)
                return out.getvalue()
            printed = call("pre-bash", {"tool_input": {"command": "tools/bb-queue.sh 12 --confirm"}})
            self.assertEqual(json.loads(printed)["hookSpecificOutput"]["permissionDecision"], "deny")
            url = "https://bitbucket.org/example-ws/example-repo/pull-requests/42"
            call("post-bash", {"tool_input": {"command": "tools/bitbucket-pr.sh create --title t --confirm"},
                               "tool_response": {"stdout": f"Created {url}\n"}})
            call("post-bash", {"tool_input": {"command": "tools/bitbucket-pr.sh list"},
                               "tool_response": {"stdout": url.replace("42", "7")}})
            call("post-bash", {"tool_input": {"command": "gh pr create"},
                               "tool_response": {"stdout": "https://github.com/example-ws/example-repo/pull/9"}})
            events = [json.loads(x) for x in (pathlib.Path(run) / "events" / "ACME-12.ndjson").read_text().splitlines()]
            self.assertEqual([(e.get("pr_repo"), e.get("pr")) for e in events if e["event"] == "post-bash"],
                             [("example-ws/example-repo", 42)])
            context = json.loads(call("session-start", {"source": "compact"}))["hookSpecificOutput"]["additionalContext"]
            self.assertIn("orchestrated session for ACME-12", context)
            self.assertIn("status/ACME-12.json", context)


if __name__ == "__main__":
    unittest.main()
