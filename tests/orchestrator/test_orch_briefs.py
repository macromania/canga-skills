"""GitHub briefs stay as they were: the worker's brief and the review job's brief, for a few GitHub run configs,
render byte for byte as the fixtures in `fixtures/briefs/` hold them. The fixtures come from the upstream script
(see `brief_fixtures.py`); a change for Jira and Bitbucket, or a new optional key left unset, must not move them.

    python3 -m unittest tests.orchestrator.test_orch_briefs
"""

import difflib
import hashlib
import importlib.util
import pathlib
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
SCRIPTS = HERE.parent.parent / "skills" / "cng-orchestrate" / "scripts"
FIXTURES = HERE / "fixtures" / "briefs"
fspec = importlib.util.spec_from_file_location("brief_fixtures_for_test", HERE / "brief_fixtures.py")
brief_fixtures = importlib.util.module_from_spec(fspec)
fspec.loader.exec_module(brief_fixtures)
orch = brief_fixtures.load(SCRIPTS / "orch.py", "orch_briefs_under_test")


class GitHubBriefs(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def test_each_config_renders_the_briefs_the_fixtures_hold(self):
        rendered = brief_fixtures.render_all(orch, self.tmp.name)
        held = {str(f.relative_to(FIXTURES)): f.read_text() for f in sorted(FIXTURES.rglob("*.md"))}
        self.assertEqual(sorted(rendered), sorted(held))
        for name, text in sorted(rendered.items()):
            with self.subTest(name):
                diff = "".join(difflib.unified_diff(held[name].splitlines(True), text.splitlines(True), "fixture", "now"))
                self.assertEqual(text, held[name], f"{name} changed:\n{diff[:3000]}")

    def test_review_rules_add_their_lines_to_both_review_job_briefs_and_nothing_else(self):
        rules = ["File at most two follow-ups per review.", "Name the test that covers each finding."]
        rendered = brief_fixtures.render(orch, self.tmp.name, "review-rules", {"events": True, "reviewers": {"rules": rules}})
        outside = "- **Comments from outside:**"
        lines = "".join(f"- {r}\n" for r in rules)
        for name in ("review-job.md", "review-job-followup.md"):
            held = (FIXTURES / "events" / name).read_text()
            self.assertEqual(rendered[name], held.replace(outside, lines + outside), name)
        for name in ("worker.md", "worker-loop.md"):
            self.assertEqual(rendered[name], (FIXTURES / "events" / name).read_text(), name)

    def test_a_review_past_the_runs_rounds_gets_the_rounds_line_and_nothing_else(self):
        rendered = brief_fixtures.render(orch, self.tmp.name, "rounds", {"events": True, "reviewers": {"rounds": 1}})
        outside = "- **Comments from outside:**"
        line = ("- **Review rounds:** this PR has had 1 full review, and the run takes 1 round. Mark a finding blocking "
                "only when the ticket's acceptance or the run's goal fails without it, or a secret leaks or a stranger "
                "gets in; write every other one as a backlog line, as the follow-ups line says.\n")
        held = (FIXTURES / "events" / "review-job-followup.md").read_text()
        self.assertEqual(rendered["review-job-followup.md"], held.replace(outside, line + outside))
        for name in ("review-job.md", "worker.md", "worker-loop.md"):
            self.assertEqual(rendered[name], (FIXTURES / "events" / name).read_text(), name)

    def test_a_follow_up_cap_and_a_docs_owner_add_their_lines_and_nothing_else(self):
        changes = {"events": True, "followups": {"max": 2, "kinds": ["bug"], "overflow_parent": 1}, "docs_owner": 6,
                   "docs_paths": ["docs/**"]}
        rendered = brief_fixtures.render(orch, self.tmp.name, "followups", changes)
        cap = ("- **Follow-up cap:** file at most 2 follow-up issues per ticket, and only of these kinds: bug. Put each "
               "other follow-up in #1 as one list item, never as an issue of its own.\n")
        docs = ("- **Documentation:** #6 owns `docs/**`. Don't edit those paths. Write what should change there, and why, "
                "in `<run>/docs-notes/5.md`, and carry on; #6's worker reads every note once the other items are done.\n")
        shared = "- **Shared database:**"
        for name in ("worker.md", "worker-loop.md"):
            held = (FIXTURES / "events" / name).read_text()
            self.assertTrue(held.endswith("into one backlog for the owner.\n"), name)
            self.assertEqual(rendered[name], held.replace(shared, docs + shared) + cap, name)
        review = ("- **Documentation:** #6 owns `docs/**`. Don't ask this PR to change them: write a documentation "
                  "finding to `<run>/docs-notes/5.md`, and name it in the review body.\n")
        followups, alarms = "- **Follow-ups:**", "- **False alarms:**"
        for name in ("review-job.md", "review-job-followup.md"):
            held = (FIXTURES / "events" / name).read_text()
            self.assertEqual(rendered[name], held.replace(followups, review + followups).replace(alarms, cap + alarms),
                             name)

    def test_a_rules_file_takes_the_place_of_the_inline_worker_rules(self):
        rules = brief_fixtures.CONFIGS["worker-rules"]["worker_rules"]
        rendered = brief_fixtures.render(orch, self.tmp.name, "rules-file", {"worker_rules": rules,
                                                                             "worker_rules_file": True})
        sha = hashlib.sha256(("# Run rules\n\n" + "".join(f"- {r}\n" for r in rules)).encode()).hexdigest()
        line = ("- **Run rules:** the run's own rules are in `<run>/rules.md`. Read it before you start and again after "
                f"every compaction, and follow it. Its SHA-256 was `{sha}` when this brief was written; if `sha256sum` "
                "prints another, keep to the rules you read last and say so in your status note.\n")
        for name, text in rendered.items():
            held = (FIXTURES / "worker-rules" / name).read_text()
            expected = held.replace("".join(f"- {r}\n" for r in rules), line) if name == "worker.md" else held
            self.assertEqual(text, expected, name)


if __name__ == "__main__":
    unittest.main()
