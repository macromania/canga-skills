"""Render the briefs a small set of GitHub run configs produce, for the fixtures in `fixtures/briefs/`.

The fixtures hold what the upstream script rendered before the Jira and Bitbucket work. `test_orch_briefs` renders
the same briefs with today's script and compares them byte for byte, so a change meant for one forge, or a new
optional key, can't move what a GitHub run's workers and Reviewers read. Regenerate them only when a brief is meant to
change, from the script whose briefs they should hold:

    python3 tests/orchestrator/brief_fixtures.py --orch skills/cng-orchestrate/scripts/orch.py \\
        --out tests/orchestrator/fixtures/briefs

Paths that differ between machines are written as `<run>` (the run folder) and `<scripts>` (the script's folder).
"""

import argparse
import importlib.util
import json
import pathlib
import sys
import tempfile

ITEM = {"n": 5, "lane": "code", "parent": 1, "slug": "five", "title": "Five"}
BASE = {
    "repo": "example-org/example-repo", "branch_prefix": "x", "parents": [1], "epic": 9, "items": [ITEM],
    "orchestrator_session": "orchestrator-session", "orchestrator_workspace": "Orchestrator",
    "allow_unattended_workers": True, "allow_public_repo": True, "gh_user": "example-bot",
}
CONFIGS = {
    "default": {},
    "light-plan": {"items": [{**ITEM, "light_plan": True}]},
    "events": {"events": True},
    "worker-rules": {"worker_rules": ["Run `make lint` before every push.",
                                      "Keep each commit under 400 changed lines."]},
}
PR = 7
HEAD = "1234567890abcdef1234567890abcdef12345678"
EARLIER = "fedcba0987654321fedcba0987654321fedcba09"
EARLIER_REVIEW = {"id": 1, "commit_id": EARLIER,
                  "html_url": f"https://github.com/example-org/example-repo/pull/{PR}#pullrequestreview-1"}
STUBBED = ("find_skill", "new_workspace", "launch", "workspaces", "ensure_hooks", "full_reviews", "session_alive",
           "read_screen")


def load(orch_path, name="orch_briefs_under_test"):
    spec = importlib.util.spec_from_file_location(name, orch_path)
    orch = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(orch)
    return orch


def render(orch, work, config, changes=None):
    """{file name: text} for one config, `CONFIGS[config]` unless `changes` names its keys: the worker's brief, its
    review-loop brief with events, and the review job's brief for a first review and for a follow-up."""
    run = pathlib.Path(work).resolve() / config
    run.mkdir(parents=True)
    cfg = {**BASE, "main_checkout": str(run / "main"), "worktree_root": str(run / "wt"),
           **(CONFIGS[config] if changes is None else changes)}
    (run / "config.json").write_text(json.dumps(cfg))
    saved = {k: getattr(orch, k) for k in STUBBED}
    sleep = orch.time.sleep
    try:
        orch.configure(str(run))
        orch.DRY = False
        orch.find_skill = lambda name: run / "skills" / name / "SKILL.md"
        orch.new_workspace = lambda name, description, cwd: ("workspace:1", "AAAAAAAA-AAAA-AAAA-AAAA-AAAAAAAAAAAA")
        orch.launch = lambda ws, command, name: None
        orch.workspaces = lambda: {}
        orch.ensure_hooks = lambda *a, **k: None
        orch.session_alive = lambda sid: False
        orch.read_screen = lambda ws, lines=6: ""
        orch.time.sleep = lambda s: None
        it = orch.defaults(dict(cfg["items"][0]), None)
        out = {"worker.md": orch.render_prompt(it)}
        if cfg.get("events"):
            out["worker-loop.md"] = orch.render_loop_prompt(it, {"pr": PR})
        st = {"items": {"5": {"status": "active", "pr": PR, "title": ITEM["title"]}}}
        brief = run / "roles" / "jobs" / f"review-{PR}-{HEAD[:7]}.md"
        for name, earlier in (("review-job.md", []), ("review-job-followup.md", [EARLIER_REVIEW])):
            orch.full_reviews = lambda pr, earlier=earlier: list(earlier)
            orch.start_review_job(st, "reviewer", PR, HEAD, None)
            out[name] = brief.read_text()
    finally:
        for k, v in saved.items():
            setattr(orch, k, v)
        orch.time.sleep = sleep
    scripts = str(pathlib.Path(orch.__file__).resolve().parent)
    return {name: text.replace(str(run), "<run>").replace(scripts, "<scripts>") for name, text in out.items()}


def render_all(orch, work):
    """{"<config>/<file name>": text} for every config."""
    return {f"{config}/{name}": text for config in CONFIGS for name, text in render(orch, work, config).items()}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--orch", required=True, help="the orch.py whose briefs the fixtures hold")
    ap.add_argument("--out", required=True, help="the fixtures folder")
    ap.add_argument("--work", help="where the run folders go (a temporary folder by default)")
    args = ap.parse_args(argv)
    orch = load(args.orch)
    with tempfile.TemporaryDirectory(dir=args.work) as work:
        briefs = render_all(orch, work)
    out = pathlib.Path(args.out)
    for name, text in sorted(briefs.items()):
        path = out / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
