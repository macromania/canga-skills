"""Tests for the run dashboard: the progress numbers and ETA, each PR's stage, the progress table, the snapshot the
loop writes, and the localhost server's guards.

    python3 -m unittest tests.orchestrator.test_orch_dashboard

Nothing touches GitHub, a multiplexer, or the network beyond a server on 127.0.0.1 that each case starts and stops.
"""

import contextlib
import http.client
import importlib.util
import io
import json
import os
import pathlib
import shlex
import stat
import tempfile
import threading
import unittest
from datetime import datetime, timedelta, timezone

HERE = pathlib.Path(__file__).resolve().parent
SCRIPTS = HERE.parent.parent / "skills" / "cng-orchestrate" / "scripts"
spec = importlib.util.spec_from_file_location("orch", SCRIPTS / "orch.py")
orch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(orch)
dashboard = orch.dashboard
REAL = {k: getattr(orch, k) for k in ("usage_by_model", "load_roles")}
REAL_DASHBOARD_URL = orch.dashboard_url


def ago(minutes):
    return (datetime.now(timezone.utc) - timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M:%SZ")


class RunDir(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = pathlib.Path(self.tmp.name)
        self.cfg = {"repo": "o/r", "main_checkout": str(self.dir / "main"), "worktree_root": str(self.dir / "wt"),
                    "branch_prefix": "x", "parents": [1], "epic": 9, "max_active": 2, "orchestrator_session": "s",
                    "items": [{"n": n, "lane": "code", "parent": 1, "slug": f"s{n}"} for n in (5, 6, 7, 8, 9)]}
        (self.dir / "config.json").write_text(json.dumps(self.cfg))
        orch.configure(str(self.dir))
        orch.DRY = False
        orch.usage_by_model = lambda ids: {}
        orch.load_roles = lambda: {}

    def tearDown(self):
        for k, v in REAL.items():
            setattr(orch, k, v)
        self.tmp.cleanup()

    def state(self, items, **extra):
        st = {"items": items, "extra": [], "started_at": ago(600), **extra}
        (self.dir / "state.json").write_text(json.dumps(st))
        return orch.load_all()


class Eta(RunDir):
    def test_no_close_yet_gives_no_estimate(self):
        st, _ = self.state({"5": {"status": "active", "spawned_at": ago(60)}})
        eta = orch.eta_estimate(st, {"active": 1, "queued": 4})
        self.assertEqual((eta["state"], eta["left"]), ("unknown", 5))

    def test_before_three_closes_waves_of_the_cap_at_the_average_cycle(self):
        st, _ = self.state({"5": {"status": "done", "spawned_at": ago(180), "closed_at": ago(60)}})
        eta = orch.eta_estimate(st, {"done": 1, "active": 1, "queued": 2})
        # 2 hours a story, 3 left in waves of 2: two waves.
        self.assertEqual(eta["hours"], 4.0)
        self.assertIn("2 waves of 2", eta["basis"])

    def test_from_three_closes_the_run_pace(self):
        items = {str(n): {"status": "done", "spawned_at": ago(600), "closed_at": ago(10)} for n in (5, 6, 7)}
        st, _ = self.state(items)
        eta = orch.eta_estimate(st, {"done": 3, "queued": 6, "held": 2})
        # 3 closed in 10 hours: 6 workable left take 20 hours; held items count for nothing.
        self.assertAlmostEqual(eta["hours"], 20.0, delta=0.2)
        self.assertEqual(eta["left"], 6)

    def test_only_held_left(self):
        st, _ = self.state({})
        self.assertEqual(orch.eta_estimate(st, {"done": 3, "held": 1})["state"], "held")
        self.assertEqual(orch.eta_estimate(st, {"done": 3})["state"], "done")


class Snapshot(RunDir):
    def setUp(self):
        super().setUp()
        self.st, self.raw = self.state({
            "5": {"status": "done", "pr": 50, "spawned_at": ago(300), "closed_at": ago(200)},
            "6": {"status": "active", "pr": 60, "session": "sess-6", "spawned_at": ago(100)},
            "7": {"status": "active", "pr": 70, "prs": [71], "session": "sess-7", "spawned_at": ago(90)},
            "8": {"status": "held", "held_why": "needs a person"},
            "12": {"status": "triage", "title": "a follow-up", "parent": 6},
            "13": {"status": "skipped", "title": "closed early"},
        }, review_heads={"60": {"head": "a" * 40, "waits": True}, "71": {"head": "c" * 40, "waits": False}},
            review_results={"71": {"verdict": "blocking", "blocking": 2, "job_head": "c" * 40, "at": ago(5)}},
            merge={"ci": {"70": {"state": "running", "at": ago(3)}}})
        (self.dir / "finished-prs.json").write_text(json.dumps({"50": {"state": "MERGED", "at": ago(200)}}))

    def test_progress_counts_every_item_once(self):
        p = orch.build_snapshot(self.st, self.raw)["progress"]
        # Item 9 has no state yet: queued. Skipped counts apart from the stories.
        self.assertEqual((p["total"], p["done"], p["remaining"], p["active"], p["queued"], p["held"], p["triage"], p["skipped"]),
                         (6, 1, 5, 2, 1, 1, 1, 1))
        self.assertEqual((p["prs_merged"], p["prs_in_review"]), (1, 3))

    def test_each_pr_gets_its_stage(self):
        orch.load_roles = lambda: {"reviewer": {"job": {"pr": 60, "head": "a" * 40, "started_at": ago(4)}}}
        stages = {r["n"]: r["stage"] for r in orch.pr_rows(self.st)}
        self.assertEqual(stages, {50: "merged", 60: "reviewing", 70: "ci", 71: "changes"})
        orch.load_roles = lambda: {}
        self.assertEqual({r["n"]: r["stage"] for r in orch.pr_rows(self.st)}[60], "review")

    def test_table_has_the_eight_rows_in_order(self):
        (self.dir / "budget-state.json").write_text(json.dumps({"spend": {"credits": 1234.4, "tokens": 0, "by_model": [], "at": ago(1)}}))
        table = orch.progress_table(orch.build_snapshot(self.st, self.raw)).splitlines()
        self.assertEqual([r.split("|")[1].strip() for r in table[2:]],
                         ["Stories", "Remaining", "In progress", "PRs merged", "PRs in review", "AI spend", "To finish", "ETA"])
        self.assertIn("| 1,234 credits ($12.34) | no budget set |", table[7])
        # One story closed and two in progress count as two stories' worth: $6.17 each, for the three left of four.
        self.assertIn("| To finish | ~$18.51 | ~$30.85 in all; $6.17 a story so far, 4 left |", table[8])
        orch.CFG["budget"] = {"usd": 25}
        self.st["budget"] = {"pause": {"pct": 50}}
        table = orch.progress_table(orch.build_snapshot(self.st, self.raw)).splitlines()
        self.assertIn("49% of the $25.00 budget; paused at the 50% checkpoint", table[7])
        self.assertIn("~$30.85 in all, past the budget", table[8])
        self.assertIn("1 changes asked, 1 in CI, 1 waiting for review", table[6])

    def test_a_fresh_spend_read_that_finds_nothing_keeps_the_ticks(self):
        (self.dir / "budget-state.json").write_text(json.dumps({"spend": {"credits": 500, "tokens": 0, "by_model": [{"model": "m"}], "at": ago(1)}}))
        self.assertEqual(orch.spend_numbers(self.st, fresh=True)["credits"], 500)
        orch.usage_by_model = lambda ids: {"m": {"credits": 700.0, "requests": 3}}
        self.assertEqual(orch.spend_numbers(self.st, fresh=True)["credits"], 700)

    def test_write_snapshot_is_private_and_history_skips_a_repeat(self):
        logs = self.dir / "logs"
        (logs / "ticks.log").write_text(f"# {ago(3)} tick\nSUMMARY active=2\nMERGED #50\n  #6 [code] w phase=x\n")
        (logs / "tick-latest.txt").write_text(f"# {ago(3)} tick\nQUESTION #7: q.md\nMERGED #50\n")
        snap = orch.write_snapshot()
        f = self.dir / "dashboard" / "snapshot.json"
        self.assertEqual(stat.S_IMODE(f.stat().st_mode), 0o600)
        self.assertEqual([a["code"] for a in snap["activity"]], ["MERGED"])
        self.assertIsNotNone(snap["activity"][0]["at"])  # the first round's time, from a log no bigger than the tail
        self.assertEqual([a["code"] for a in snap["attention"]], ["QUESTION"])
        orch.write_snapshot()
        self.assertEqual(len((self.dir / "dashboard" / "history.ndjson").read_text().splitlines()), 1)

    def test_dry_run_writes_nothing(self):
        orch.DRY = True
        self.assertIsNone(orch.write_snapshot())
        self.assertFalse((self.dir / "dashboard" / "snapshot.json").exists())

    def test_no_row_carries_a_session_id(self):
        orch.load_roles = lambda: {"reviewer": {"mode": "jobs", "session": "role-sess", "sessions": ["a"],
                                                "job": {"pr": 60, "head": "a" * 40, "session": "job-sess"}}}
        text = json.dumps(orch.build_snapshot(self.st, self.raw))
        for sid in ("sess-6", "sess-7", "role-sess", "job-sess"):
            self.assertNotIn(sid, text)

    def test_no_line_on_the_page_carries_a_session_id(self):
        ids = ["5e000101-aaaa-4bbb-8ccc-000000000101", "7D2E9A14-3C5B-4F60-8A71-2B9C0D1E2F33",
               "0f4c2a9e-1b7d-4e55-9a10-3c2d8e7f6a01", "a1b2c3d4-0000-4000-8000-000000000099"]
        lines = [f"SPAWNED #6 in workspace:41 (session {ids[0]})", f"REVIEW_JOB #60: Reviewer A reviews head abc (session {ids[1]})",
                 f"FRESH #7: review loop in a new session {ids[2]} (was {ids[3]})"]
        logs = self.dir / "logs"
        (logs / "ticks.log").write_text(f"# {ago(3)} tick\n" + "\n".join(lines) + "\n")
        (logs / "tick-latest.txt").write_text(f"# {ago(3)} tick\nATTENTION #6: restart failed (session {ids[0]})\n")
        snap = orch.build_snapshot(self.st, self.raw)
        text = json.dumps(snap)
        for sid in ids:
            self.assertNotIn(sid, text)
            self.assertNotIn(sid.lower(), text.lower())
        self.assertEqual([a["text"] for a in snap["activity"]][-1], "SPAWNED #6 in workspace:41")

    def test_a_parked_item_is_in_progress_and_left_for_the_eta(self):
        st, raw = self.state({**{str(n): {"status": "done", "spawned_at": ago(600), "closed_at": ago(10)} for n in (5, 6, 7)},
                              "8": {"status": "parked", "spawned_at": ago(300)}, "9": {"status": "active", "spawned_at": ago(60)}})
        p = orch.build_snapshot(st, raw)["progress"]
        self.assertEqual((p["active"], p["parked"], p["in_progress"], p["remaining"], p["eta"]["left"]), (1, 1, 2, 2, 2))
        self.assertIn("1 parked in the merge queue", orch.progress_table(orch.build_snapshot(st, raw)))


class ServeChoice(RunDir):
    def test_on_demand_is_the_default_and_serves_nothing(self):
        self.assertEqual(orch.dashboard_conf()["serve"], "on-demand")
        self.assertIsNone(orch.start_dashboard())
        self.assertFalse((self.dir / "dashboard" / "server.json").exists())

    def test_with_the_loop_the_loop_serves_it(self):
        self.cfg["dashboard"] = {"serve": "loop"}
        (self.dir / "config.json").write_text(json.dumps(self.cfg))
        orch.configure(str(self.dir))
        with contextlib.redirect_stdout(io.StringIO()):
            srv = orch.start_dashboard()
        try:
            self.assertIsNotNone(srv)
            self.assertEqual(orch.dashboard_url(), srv.url)
        finally:
            srv.shutdown()
            srv.server_close()

    def test_configure_refuses_an_unknown_choice(self):
        for bad in ({"serve": "sometimes"}, {"serve": "loop", "port": "80"}, "loop"):
            self.cfg["dashboard"] = bad
            (self.dir / "config.json").write_text(json.dumps(self.cfg))
            with self.assertRaises(SystemExit):
                orch.configure(str(self.dir))

    def test_the_command_survives_a_space_in_the_run_folder(self):
        spaced = self.dir / "my run"
        spaced.mkdir()
        (spaced / "config.json").write_text(json.dumps(self.cfg))
        orch.configure(str(spaced))
        words = shlex.split(orch.dashboard_command())
        self.assertEqual(words[2:], ["--dir", str(spaced.resolve()), "dashboard", "serve"])
        self.assertTrue(words[1].endswith("orch.py"))

    def test_progress_ends_with_the_command_or_the_address(self):
        self.state({"5": {"status": "active"}})
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            orch.cmd_progress(False)
        self.assertIn(orch.DASHBOARD_ON_DEMAND, out.getvalue())
        self.assertIn(f"```bash\n{orch.dashboard_command()}\n```", out.getvalue())
        orch.dashboard_url = lambda newer_than=0.0: "http://127.0.0.1:1/t/"
        try:
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                orch.cmd_progress(False)
        finally:
            orch.dashboard_url = REAL_DASHBOARD_URL
        self.assertIn("Dashboard: http://127.0.0.1:1/t/", out.getvalue())
        self.assertNotIn("dashboard serve", out.getvalue())


class Wiring(RunDir):
    """The loop and the scheduled tick keep the snapshot current, and the loop follows `dashboard.serve`."""

    def setUp(self):
        super().setUp()
        self.real = {k: getattr(orch, k) for k in ("tick", "quick_tick", "wake_orchestrator", "rate_remaining")}
        orch.tick = lambda roles=True: ["SUMMARY active=1", "MERGED #50"]
        orch.rate_remaining = lambda: None
        orch.wake_orchestrator = lambda lines, conf: None

    def tearDown(self):
        for k, v in self.real.items():
            setattr(orch, k, v)
        super().tearDown()

    def test_a_scheduled_tick_writes_the_lines_and_the_snapshot(self):
        args = orch.build_parser().parse_args(["--dir", str(self.dir), "tick"])
        with contextlib.redirect_stdout(io.StringIO()):
            orch.dispatch(args)
        self.assertIn("MERGED #50", (self.dir / "logs" / "tick-latest.txt").read_text())
        self.assertTrue((self.dir / "dashboard" / "snapshot.json").exists())

    def test_a_loop_round_writes_the_lines_and_the_snapshot(self):
        with contextlib.redirect_stdout(io.StringIO()):
            orch.loop_round(True, False)
        self.assertIn("MERGED #50", (self.dir / "logs" / "ticks.log").read_text())
        snap = json.loads((self.dir / "dashboard" / "snapshot.json").read_text())
        self.assertEqual([a["code"] for a in snap["activity"]], ["MERGED"])

    def test_the_loop_follows_a_change_of_serve(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertIsNone(orch.sync_dashboard(None))  # on demand: nothing starts
            self.cfg["dashboard"] = {"serve": "loop"}
            (self.dir / "config.json").write_text(json.dumps(self.cfg))
            orch.configure(str(self.dir))
            srv = orch.sync_dashboard(None)
            self.assertIsNotNone(srv)
            self.assertIs(orch.sync_dashboard(srv), srv)
            self.cfg["dashboard"] = {"serve": "on-demand"}
            (self.dir / "config.json").write_text(json.dumps(self.cfg))
            orch.configure(str(self.dir))
            self.assertIsNone(orch.sync_dashboard(srv))
        self.assertIsNone(orch.dashboard_url())

    def test_a_dead_port_is_no_dashboard(self):
        # The pid is alive (this process), but nothing listens on the port it names.
        free = orch.socket.socket()
        free.bind(("127.0.0.1", 0))
        port = free.getsockname()[1]
        free.close()
        (self.dir / "dashboard").mkdir(exist_ok=True)
        (self.dir / "dashboard" / "server.json").write_text(json.dumps({"pid": os.getpid(), "port": port,
                                                                         "url": f"http://127.0.0.1:{port}/t/"}))
        self.assertIsNone(orch.dashboard_url())

    def test_a_dashboard_value_that_is_no_object_ends_nothing(self):
        orch.CFG["dashboard"] = "loop"  # a hand edit the next configure refuses; until then, nothing reading it may fail
        self.assertEqual(orch.dashboard_conf()["serve"], "on-demand")
        self.assertIsNone(orch.sync_dashboard(None))
        orch.CFG["dashboard"] = {"serve": "loop", "port": "abc"}
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertIsNone(orch.start_dashboard())

    def test_the_loop_leaves_a_dashboard_the_person_started(self):
        mine = dashboard.start(self.dir / "dashboard", assets=dashboard.ASSETS)
        try:
            self.cfg["dashboard"] = {"serve": "loop"}
            (self.dir / "config.json").write_text(json.dumps(self.cfg))
            orch.configure(str(self.dir))
            self.assertIsNone(orch.start_dashboard())
            self.assertEqual(orch.dashboard_url(), mine.url)
        finally:
            mine.shutdown()
            mine.server_close()

    def test_a_loop_run_whose_server_is_down_says_so(self):
        self.cfg["dashboard"] = {"serve": "loop"}
        (self.dir / "config.json").write_text(json.dumps(self.cfg))
        orch.configure(str(self.dir))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            orch.cmd_progress(False)
        self.assertIn(orch.DASHBOARD_LOOP_DOWN, out.getvalue())
        self.assertNotIn("on demand", out.getvalue())
        with self.assertRaises(SystemExit) as e:
            orch.cmd_dashboard("url")
        self.assertIn("loop start", str(e.exception))

    def test_set_refuses_a_bad_dashboard_value_and_writes_nothing(self):
        before = (self.dir / "config.json").read_text()
        with self.assertRaises(SystemExit):
            orch.cmd_set("dashboard.serve", "sometimes")
        self.assertEqual((self.dir / "config.json").read_text(), before)


class JiraBitbucket(unittest.TestCase):
    """A run on Jira and Bitbucket: item ids are keys, and the page's links go to Jira and Bitbucket."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = pathlib.Path(self.tmp.name)
        self.cfg = {
            "tracker": "jira", "forge": "bitbucket", "main_checkout": str(self.dir / "main"),
            "worktree_root": str(self.dir / "wt"), "branch_prefix": "x", "events": True, "orchestrator_session": "s",
            "items": [{"n": "ACME-4", "slug": "four"}, {"n": "ACME-6", "slug": "six", "after": ["ACME-4"]}],
            "jira": {"epic": "ACME-1", "record_parents": ["ACME-3"], "followups_parent": "ACME-9",
                     "site": "example.atlassian.net"},
            "bitbucket": {"workspace": "example-ws", "repo": "example-repo", "required_status_keys": ["ci:build"],
                          "pr_tool_hint": "`tools/pr create`", "run_account": "{00000000-0000-4000-8000-000000000000}"},
        }
        (self.dir / "config.json").write_text(json.dumps(self.cfg))
        orch.configure(str(self.dir))
        orch.DRY = False
        orch.usage_by_model = lambda ids: {}
        orch.load_roles = lambda: {}

    def tearDown(self):
        for k, v in REAL.items():
            setattr(orch, k, v)
        self.tmp.cleanup()

    def test_keys_labels_and_links(self):
        st = {"items": {"ACME-4": {"status": "parked", "pr": 41, "spawned_at": ago(90)},
                        "ACME-12": {"status": "triage", "title": "a follow-up"}}, "extra": []}
        (self.dir / "state.json").write_text(json.dumps(st))
        (self.dir / "merge-queue.json").write_text(json.dumps({"41": {"pr": 41, "state": "queued", "at": ago(5)}}))
        snap = orch.build_snapshot(*orch.load_all())
        self.assertEqual([i["n"] for i in snap["items"]], ["ACME-4", "ACME-6", "ACME-12"])
        self.assertEqual(snap["items"][1]["after"], ["ACME-4"])
        self.assertEqual(snap["run"]["links"], {"item": "https://example.atlassian.net/browse/{id}",
                                                "pr": "https://bitbucket.org/example-ws/example-repo/pull-requests/{id}"})
        self.assertEqual({p["n"]: p["stage"] for p in snap["prs"]}, {41: "queue"})
        self.assertEqual(snap["progress"]["in_progress"], 1)

    def test_every_merge_queue_state_has_a_stage(self):
        cases = {"posting": "queue", "pending": "queue", "unsure": "queue", "ui": "person", "gated": "person",
                 "held": "person", "merged": "merged", "closed": "closed", "cleared": None}
        for state, stage in cases.items():
            self.assertEqual(orch.queue_stage({"state": state}), stage, state)
        for outcome, stage in (("retry", "queue"), ("classify", "person"), ("return", "failed")):
            self.assertEqual(orch.queue_stage({"state": "left", "outcome": outcome}), stage, outcome)

    def test_an_empty_jira_site_links_items_nowhere(self):
        self.cfg["jira"]["site"] = ""
        (self.dir / "config.json").write_text(json.dumps(self.cfg))
        orch.configure(str(self.dir))
        self.assertIsNone(orch.dashboard_links()["item"])


class Server(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = pathlib.Path(self.tmp.name)
        self.assets = root / "assets"
        (self.assets / "assets").mkdir(parents=True)
        (self.assets / "index.html").write_text("<p>page</p>")
        (self.assets / "assets" / "app.js").write_text("1")
        (root / "secret.txt").write_text("run folder file")
        self.folder = root / "run" / "dashboard"
        self.srv = dashboard.make_server(self.folder, assets=self.assets)
        (self.folder / "snapshot.json").write_text('{"schema": 1}')
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.port = self.srv.server_address[1]

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        self.tmp.cleanup()

    def get(self, path, host=None, method="GET"):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        c.putrequest(method, path, skip_host=True)
        c.putheader("Host", host or f"127.0.0.1:{self.port}")
        c.endheaders()
        r = c.getresponse()
        body = r.read()
        c.close()
        return r, body

    def test_serves_the_page_and_snapshot_under_the_token_only(self):
        t = self.srv.token
        r, body = self.get(f"/{t}/")
        self.assertEqual((r.status, body), (200, b"<p>page</p>"))
        self.assertIn("frame-ancestors 'none'", r.getheader("Content-Security-Policy"))
        r, body = self.get(f"/{t}/snapshot.json")
        self.assertEqual((r.status, r.getheader("Cache-Control")), (200, "no-store"))
        self.assertEqual(self.get("/")[0].status, 404)
        self.assertEqual(self.get(f"/{t}")[0].status, 308)
        self.assertEqual(self.get(f"/{t}/", method="HEAD")[0].status, 200)

    def test_refuses_another_host_and_anything_outside_the_build(self):
        t = self.srv.token
        self.assertEqual(self.get(f"/{t}/", host="attacker.example")[0].status, 421)
        for path in (f"/{t}/../secret.txt", f"/{t}/%2e%2e/secret.txt", f"/{t}/assets/../../secret.txt", f"/{t}/token"):
            self.assertEqual(self.get(path)[0].status, 404, path)
        self.assertEqual(self.get(f"/{t}/", method="POST")[0].status, 501)

    def test_every_start_takes_a_new_secret_address(self):
        # A token caught by whoever held the port while the server was down must open nothing afterwards.
        again = dashboard.start(self.folder, assets=self.assets)
        try:
            self.assertNotEqual(again.token, self.srv.token)
            self.assertGreaterEqual(len(again.token), 22)
            rec = self.folder / "server.json"
            self.assertEqual(stat.S_IMODE(rec.stat().st_mode), 0o600)
            self.assertIn(again.token, json.loads(rec.read_text())["url"])
            self.assertFalse((self.folder / "token").exists())
        finally:
            again.shutdown()
            again.server_close()


if __name__ == "__main__":
    unittest.main()
