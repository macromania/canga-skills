"""GitHub briefs stay as they were: the worker's brief and the review job's brief, for a few GitHub run configs,
render byte for byte as the fixtures in `fixtures/briefs/` hold them. The fixtures come from the upstream script
(see `brief_fixtures.py`); a change for Jira and Bitbucket, or a new optional key left unset, must not move them.

    python3 -m unittest tests.orchestrator.test_orch_briefs
"""

import difflib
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


if __name__ == "__main__":
    unittest.main()
