#!/usr/bin/env python3
"""Write a synthetic cng-orchestrate run folder for the dashboard: invented stories, PRs, reviews and spend.

    python3 dashboard/demo/make_demo.py <folder> [--jira] [--loop-pid <pid>]

Then serve it with `python3 skills/cng-orchestrate/scripts/orch.py --dir <folder> dashboard serve`. With
`--loop-pid` the run's loop shows as live while that process runs (any long-lived process will do, such as
`sleep 3600`). `--jira` makes a Jira and Bitbucket run: Jira keys, a parked worker, and PRs in the merge queue.

Everything here is made up; name the folder `synthetic-demo` so the page says so. The script ends by writing the
dashboard's snapshot with orch.py itself, so the page shows exactly what it wrote.
"""

import argparse
import importlib.util
import json
import os
import pathlib
from datetime import datetime, timedelta, timezone

ORCH = pathlib.Path(__file__).resolve().parents[2] / "skills" / "cng-orchestrate" / "scripts" / "orch.py"
TITLES = [
    "Rate-limit the public search API", "Paginate the order history endpoint", "Move image resizing off the request path",
    "Retry failed webhook deliveries with backoff", "Add an audit log for admin role changes",
    "Cache product availability for 30 seconds", "Fix the flaky checkout end-to-end test",
    "Split the CI test job into four shards", "Show delivery estimates on the basket page",
    "Validate postcode format before address lookup", "Stop logging full card fingerprints",
    "Expire password reset links after 30 minutes", "Add a health endpoint for the worker queue",
    "Translate order emails into Welsh", "Remove the legacy coupon service", "Index orders by customer and created date",
    "Compress API responses over 1 KB", "Track basket abandonment as an event", "Pin the Playwright version in CI",
    "Surface stock warnings in the admin list", "Make search results keyboard navigable",
    "Batch inventory updates from suppliers", "Follow-ups from the review of the webhook retries",
]
# Hours after the start at which each story's worker started and, when done, closed.
DONE = {0: (0.0, 3.1), 1: (0.05, 4.0), 2: (0.1, 6.2), 3: (3.2, 7.5), 4: (4.1, 8.1), 5: (6.3, 10.4), 6: (7.6, 11.0),
        7: (8.2, 12.9), 10: (11.1, 15.2), 11: (13.0, 16.8)}
RUNNING = {8: (15.3, "review-loop", 70, "Second review round: fixing the stale estimate when the postcode changes"),
           9: (16.9, "implementing", 48, "Validation in place for UK formats; adding the BFPO exception and tests"),
           12: (17.6, "planning", 22, "Reading the queue client; the plan names the probe interval and the 503 body")}
HELD = 21
PARKED = 13  # Jira and Bitbucket only: a worker set aside while its PR waits in the merge queue
CI_LANE = {6, 7, 18}
AFTER = {14: [4], 15: [1], 16: [5], 19: [5, 15], 22: [3]}


def ts(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data if isinstance(data, str) else json.dumps(data, indent=2))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder")
    ap.add_argument("--jira", action="store_true", help="a Jira and Bitbucket run")
    ap.add_argument("--loop-pid", type=int, help="a running process that stands in for the loop")
    args = ap.parse_args()
    out = pathlib.Path(args.folder).expanduser().resolve()
    jira = args.jira
    now = datetime.now(timezone.utc).replace(microsecond=0)
    start = now - timedelta(hours=18, minutes=20)

    def ago(**kw):
        return ts(now - timedelta(**kw))

    def at(hours):
        return ts(start + timedelta(hours=hours))

    def key(i):
        return f"ACME-{101 + i}" if jira else 101 + i

    def label(i):
        return key(i) if jira else f"#{key(i)}"

    def pr(i):
        return 2201 + i * 3

    extra_pr = pr(3) + 1  # the follow-up PR of a story already done, still open
    follow_up = "ACME-125" if jira else 125
    follow_label = follow_up if jira else f"#{follow_up}"
    items = []
    for i in range(len(TITLES)):
        parent = ("ACME-12" if i < 11 else "ACME-15") if jira else (12 if i < 11 else 15)
        it = {"n": key(i), "lane": "ci" if i in CI_LANE else "code", "parent": parent, "slug": f"s{101 + i}"}
        if i in AFTER:
            it["after"] = [key(a) for a in AFTER[i]]
        if i in (6, 18, 22):
            it["light_plan"] = True
        items.append(it)
    cfg = {"main_checkout": "/tmp/demo-main", "worktree_root": "/tmp/demo-wt", "branch_prefix": "agent", "items": items,
           "max_active": 3, "lane_caps": {"ci": 1}, "harness": "copilot", "multiplexer": "cmux", "events": True,
           "allow_unattended_workers": True, "allow_public_repo": True, "worker_model": "claude-opus-5.5",
           "orchestrator_session": "00000000-0000-4000-8000-0000000000aa", "orchestrator_workspace": "Orchestrator",
           "credits": {"budget": 60000, "usd_per_credit": 0.01}, "decisions": {"file": str(out / "decisions.md")},
           "dashboard": {"serve": "on-demand"}}
    if jira:
        cfg.update(tracker="jira", forge="bitbucket",
                   jira={"site": "example.atlassian.net", "epic": "ACME-1", "record_parents": ["ACME-3"],
                         "followups_parent": "ACME-9"},
                   bitbucket={"workspace": "acme", "repo": "storefront", "required_status_keys": ["ci:build"],
                              "pr_tool_hint": "`tools/pr create`", "run_account": "{00000000-0000-4000-8000-000000000000}"},
                   merge={"enabled": True, "title_prefix": "[Agent]"})
    else:
        cfg.update(repo="acme/storefront", parents=[12, 15], epic=9, gh_user="demo-bot",
                   merge={"enabled": True, "ci_slots": 1})
    write(out / "config.json", cfg)

    st = {"items": {}, "extra": [], "started_at": ts(start - timedelta(minutes=12))}
    for i, title in enumerate(TITLES):
        rt = {"status": "queued", "title": title, "parent": items[i]["parent"]}
        if i in DONE:
            spawned, closed = DONE[i]
            rt.update(status="done", spawned_at=at(spawned), closed_at=at(closed), closed_why="ticket closed", pr=pr(i))
        elif i in RUNNING:
            spawned, phase, minutes, note = RUNNING[i]
            rt.update(status="active", spawned_at=at(spawned), phase=phase, phase_since=ago(minutes=minutes),
                      ws_ref=f"workspace:{41 + i}", restarts=0, nudges=0, session=f"00000000-0000-4000-8000-{i:012d}")
            if phase != "planning":
                rt["pr"] = pr(i)
            write(out / "status" / f"{key(i)}.json", json.dumps({"phase": phase, "pr": rt.get("pr"), "note": note}) + "\n")
        elif i == HELD:
            rt.update(status="held", held_why="needs a staging API key only the owner can issue")
        elif i == PARKED and jira:
            rt.update(status="parked", spawned_at=at(12.0), pr=pr(i))
        st["items"][str(key(i))] = rt
    st["items"][str(key(9))]["slow_reported_at"] = ago(minutes=5)
    st["items"][str(key(8))]["nudges"] = 1
    st["items"][str(key(3))]["prs"] = [extra_pr]
    st["items"][str(follow_up)] = {"status": "triage", "title": "[follow-up] Webhook retries ignore the Retry-After header",
                                   "parent": key(3), "seen_at": ago(minutes=9)}
    st["items"]["ACME-126" if jira else "126"] = {"status": "skipped", "title": "Upgrade the image CDN client",
                                                  "parent": items[0]["parent"]}
    write(out / "questions" / f"{key(12)}.md", "Should the health endpoint expose queue depth publicly?\n")
    heads = {pr(8): "9f3c1ab72d4e5f6a7b8c9d0e1f2a3b4c5d6e7f80", pr(9): "4b7e2c9d1a0f3e5b6c8d9e0f1a2b3c4d5e6f7a81",
             extra_pr: "7a1d3e5f9b2c4d6e8f0a1b2c3d4e5f6a7b8c9d02"}
    st["review_heads"] = {str(p): {"head": h, "waits": p == pr(9)} for p, h in heads.items()}
    st["review_results"] = {
        str(pr(8)): {"pr": pr(8), "verdict": "blocking", "blocking": 2, "job_head": heads[pr(8)], "at": ago(minutes=31),
                     "note": "Estimate goes stale on postcode change; missing test for Sunday cut-off"},
        str(extra_pr): {"pr": extra_pr, "verdict": "ready", "blocking": 0, "job_head": heads[extra_pr], "at": ago(minutes=14),
                        "note": "Retry jitter bounded; tests cover the 429 path"}}
    if jira:
        write(out / "merge-queue.json", {
            str(pr(PARKED)): {"pr": pr(PARKED), "item": key(PARKED), "state": "queued", "position": 1, "at": ago(minutes=12)},
            str(extra_pr): {"pr": extra_pr, "item": key(3), "state": "ui", "at": ago(minutes=20)}})
    else:
        st["merge"] = {"ci": {str(extra_pr): {"head": heads[extra_pr][:12], "state": "running", "since": ago(minutes=6),
                                              "at": ago(minutes=6)}},
                       "waits": {str(extra_pr): {"head": heads[extra_pr][:12], "why": "CI gate running",
                                                 "since": ago(minutes=6)}}}
    st["machine"] = {"last": {"load15": 7.4, "free": 38, "at": ago(minutes=3)}}
    write(out / "state.json", st)
    write(out / "finished-prs.json", {str(pr(i)): {"state": "MERGED", "at": at(closed - 0.1)} for i, (_, closed) in DONE.items()})
    write(out / "roles" / "reviewer.json", {
        "role": "reviewer", "mode": "jobs", "ref": "workspace:61", "name": "Reviewer A jobs",
        "workspace": "00000000-0000-4000-8000-000000000061", "sessions": [f"r{i}" for i in range(14)],
        "job": {"pr": pr(9), "head": heads[pr(9)][:16], "item": key(9), "session": "r14", "started_at": ago(minutes=11)}})
    write(out / "roles" / "reviewer2.json", {
        "role": "reviewer2", "mode": "jobs", "ref": "workspace:62", "name": "Reviewer B jobs",
        "workspace": "00000000-0000-4000-8000-000000000062", "sessions": [f"s{i}" for i in range(6)], "job": None})
    pid = args.loop_pid or os.getpid()  # this script's own pid is gone once it exits: the loop then shows as stopped
    write(out / "loop.json", {"pid": pid, "running_since": ago(hours=18, minutes=25), "last_round": ago(seconds=50),
                              "last_tick": ago(minutes=4), "orchestrator_name": "Orchestrator · synthetic demo"})
    write(out / "budget-state.json", {
        "disk_gb": 212.4, "credits": 41837,
        "spend": {"credits": 41837.2, "tokens": 0, "at": ago(minutes=4), "by_model": [
            {"model": "claude-opus-5.5", "credits": 37120, "tokens": 0, "requests": 2840},
            {"model": "gpt-6.1-sol", "credits": 3904, "tokens": 0, "requests": 611},
            {"model": "claude-haiku-5.5", "credits": 813, "tokens": 0, "requests": 902}]},
        "actions_reading": None if jira else {"spent": 61.4, "budget": 200, "state": "OK"}})
    write(out / "decisions.md", "# Decisions\n\n" + "".join(f"## D-{d} Synthetic decision {d}\n\n" for d in range(1, 6)))

    def sid(i):
        return f"00000000-0000-4000-8000-{i:012d}"

    # The shapes the loop writes, session ids included: the page leaves them out.
    rounds = [
        (0.0, [f"SPAWNED {label(i)} in workspace:{41 + i} (session {sid(i)})" for i in range(3)]),
        (3.0, [f"MERGED #{pr(0)}: squash-merged", f"CLOSED {label(0)}: ticket closed"]),
        (5.5, [f"SLOW {label(2)}: implementing for 251 min (expected under 240)"]),
        (8.0, [f"MERGED #{pr(4)}", f"CLOSED {label(4)}: ticket closed", f"DECISION D-4 recorded for {label(14)}"]),
        (12.8, [f"CI_PASSED #{pr(7)}", f"MERGED #{pr(7)}", f"CLOSED {label(7)}: ticket closed"]),
        (16.7, [f"MERGED #{pr(11)}", f"CLOSED {label(11)}: ticket closed"]),
        (17.2, [f"REVIEW_JOB #{pr(8)}: Reviewer A reviews head 9f3c1ab72 (session {sid(901)})",
                f"HUMAN_ADDED {label(HELD)}: staging API key"]),
        (17.6, [f"SPAWNED {label(12)} in workspace:53 (session {sid(12)})", f"REVIEW_DONE #{pr(8)}: Reviewer A, blocking",
                f"FRESH {label(8)}: review loop in a new session {sid(908)} (was {sid(8)})"]),
        (18.05, [f"NEW {follow_label} under {label(3)}: [follow-up] Webhook retries ignore the Retry-After header",
                 f"REVIEW_JOB #{pr(9)}: Reviewer A reviews head 4b7e2c9d1 (session {sid(902)})",
                 f"SLOW {label(9)}: implementing for 248 min (expected under 240)"]),
    ]
    log = []
    for hours, lines in rounds:
        log.append(f"# {at(hours)} tick")
        log.extend(lines)
    write(out / "logs" / "ticks.log", "\n".join(log) + "\n")
    write(out / "logs" / "tick-latest.txt", f"# {ago(minutes=4)} tick\n"
          f"TRIAGE {follow_label}: [follow-up] Webhook retries ignore the Retry-After header\n"
          f"QUESTION {label(12)}: questions/{key(12)}.md\n"
          f"SLOW {label(9)}: implementing for 248 min (expected under 240); read its screen and cut what the work doesn't need\n")
    hist, hours = [], 0.0
    closes = sorted(closed for _, closed in DONE.values())
    while hours <= 18.33:
        done = sum(1 for c in closes if c <= hours)
        hist.append({"at": at(hours), "total": len(TITLES) + (hours > 18.05), "done": done, "active": 3, "merged": done,
                     "in_review": 1 + (hours > 15) + (hours > 17.2), "credits": round(41837 * (hours / 18.33) ** 1.08),
                     "tokens": 0})
        hours += 1 / 6
    write(out / "dashboard" / "history.ndjson", "\n".join(json.dumps(p) for p in hist) + "\n")

    spec = importlib.util.spec_from_file_location("orch", ORCH)
    orch = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(orch)
    orch.configure(str(out))
    orch.usage_by_model = lambda ids: {}  # the spend above is the demo's; this machine's own records stay out
    snap = orch.write_snapshot()
    if snap is None:
        raise SystemExit(f"couldn't write the snapshot; see {out / 'logs' / 'orch.log'}")
    print(f"{out}: {snap['progress']['total']} stories, {len(snap['prs'])} PRs. Serve it with:\n"
          f"python3 {ORCH} --dir {out} dashboard serve")


if __name__ == "__main__":
    main()
