"""Unit tests for the repository tooling: skill checks and the leak scan."""
import importlib.util
import json
import pathlib
import re
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent


def load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


check_skills = load("check_skills", "scripts/check_skills.py")
leak_scan = load("leak_scan", "scripts/leak_scan.py")

SKILL_MD = """---
name: {name}
description: >-
  Does a thing.
  USE FOR: tests.
  DO NOT USE FOR: anything else.
license: MIT
disable-model-invocation: {flag}
user-invocable: true
metadata:
  version: "0.1.0"
---

# Body
"""


class Frontmatter(unittest.TestCase):
    def test_parses_folded_description_nested_map_and_literal_booleans(self):
        fm, body = check_skills.parse_frontmatter(SKILL_MD.format(name="cng-x", flag="true"))
        self.assertEqual(fm["description"], "Does a thing. USE FOR: tests. DO NOT USE FOR: anything else.")
        self.assertIs(fm["disable-model-invocation"], True)
        self.assertEqual(fm["metadata"], {"version": "0.1.0"})
        self.assertIn("# Body", body)

    def test_quoted_true_is_a_string_not_a_boolean(self):
        fm, _ = check_skills.parse_frontmatter(SKILL_MD.format(name="cng-x", flag='"true"'))
        self.assertEqual(fm["disable-model-invocation"], "true")

class CheckSkill(unittest.TestCase):
    def make(self, root, folder, name, flag="true", readme=True, license_copy="MIT License\n", license_key="license: MIT",
             codex_policy="policy:\n  allow_implicit_invocation: false\n"):
        d = root / "skills" / folder
        d.mkdir(parents=True)
        (d / "SKILL.md").write_text(SKILL_MD.format(name=name, flag=flag).replace("license: MIT", license_key))
        if codex_policy is not None:
            (d / "agents").mkdir()
            (d / "agents" / "openai.yaml").write_text(codex_policy)
        if readme:
            (d / "README.md").write_text("# x\n")
        (root / "LICENSE").write_text("MIT License\n")
        if license_copy is not None:
            (d / "LICENSE.txt").write_text(license_copy)
        e = root / "evals" / folder
        e.mkdir(parents=True)
        (e / "eval.yaml").write_text(f"skill: {name}\n")
        return d

    def run_check(self, **kw):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            old = check_skills.ROOT
            check_skills.ROOT = root
            try:
                return check_skills.check_skill(self.make(root, **kw))
            finally:
                check_skills.ROOT = old

    def test_a_valid_skill_has_no_errors(self):
        self.assertEqual(self.run_check(folder="cng-x", name="cng-x"), [])

    def test_name_must_match_folder(self):
        self.assertTrue(any("must equal the folder name" in e for e in self.run_check(folder="cng-x", name="cng-y")))

    def test_quoted_true_is_rejected(self):
        self.assertTrue(any("literal true" in e for e in self.run_check(folder="cng-x", name="cng-x", flag='"true"')))

    def test_an_on_demand_skill_needs_the_codex_guard(self):
        self.assertTrue(any("missing agents/openai.yaml" in e for e in self.run_check(folder="cng-x", name="cng-x", codex_policy=None)))
        guard = "  allow_implicit_invocation: false\n"
        for weak in ("policy:\n  allow_implicit_invocation: true\n", "policy:\n  # allow_implicit_invocation: false\n",
                     "interface:\n" + guard, "policy:\n  other:\n  " + guard, "policy:\n  other: |\n  " + guard,
                     "policy:\n" + guard + "  allow_implicit_invocation: true\n", "policy:\n" + guard + 'interface:\n  display_name: "x\n',
                     "policy:\n" + guard + "policy:\n", 'policy:\n  allow_implicit_invocation: "false"\n'):
            errs = self.run_check(folder="cng-x", name="cng-x", codex_policy=weak)
            self.assertTrue(any("agents/openai.yaml:" in e for e in errs), weak)
        self.assertEqual(self.run_check(folder="cng-x", name="cng-x", codex_policy='interface:\n  display_name: "X"\n\npolicy:\n' + guard), [])

    def test_a_skill_the_model_may_start_needs_no_codex_guard(self):
        self.assertEqual(self.run_check(folder="cng-x", name="cng-x", flag="false", codex_policy=None), [])

    def test_readme_is_required(self):
        self.assertTrue(any("README.md" in e for e in self.run_check(folder="cng-x", name="cng-x", readme=False)))

    def test_license_copy_is_required(self):
        self.assertTrue(any("missing LICENSE.txt" in e for e in self.run_check(folder="cng-x", name="cng-x", license_copy=None)))

    def test_license_copy_must_match_the_root(self):
        errs = self.run_check(folder="cng-x", name="cng-x", license_copy="Edited\n")
        self.assertTrue(any("byte-identical copy of the root LICENSE" in e for e in errs))

    def test_license_key_is_required(self):
        self.assertTrue(any("'license' must be" in e for e in self.run_check(folder="cng-x", name="cng-x", license_key="")))

    def test_repository_skills_pass(self):
        self.assertEqual(check_skills.main([]), 0)

class SkillsSh(unittest.TestCase):
    def check(self, data):
        with tempfile.TemporaryDirectory() as tmp:
            f = pathlib.Path(tmp) / "skills.sh.json"
            f.write_text(data if isinstance(data, str) else json.dumps(data))
            return check_skills.check_skills_sh(f, ["cng-a", "cng-b"])

    def test_every_skill_in_one_group_passes(self):
        self.assertEqual(self.check({"groupings": [{"title": "A", "skills": ["cng-a"]}, {"title": "B", "skills": ["cng-b"]}]}), [])

    def test_a_skill_left_out_is_reported(self):
        self.assertTrue(any("'cng-b' is in no grouping" in e for e in self.check({"groupings": [{"title": "A", "skills": ["cng-a"]}]})))

    def test_an_unknown_skill_is_reported(self):
        errs = self.check({"groupings": [{"title": "A", "skills": ["cng-a", "cng-b", "cng-c"]}]})
        self.assertTrue(any("'cng-c', which is not a folder" in e for e in errs))

    def test_a_repeated_skill_is_reported(self):
        errs = self.check({"groupings": [{"title": "A", "skills": ["cng-a", "cng-b"]}, {"title": "B", "skills": ["cng-a"]}]})
        self.assertTrue(any("repeats 'cng-a'" in e for e in errs))

    def test_invalid_json_and_keys_are_reported(self):
        self.assertTrue(any("not valid JSON" in e for e in self.check("{")))
        errs = self.check({"groupings": [{"title": "A", "skills": ["cng-a", "cng-b"], "icon": "x"}], "extra": 1})
        self.assertTrue(any("unknown key 'extra'" in e for e in errs))
        self.assertTrue(any("unknown key 'icon'" in e for e in errs))


class LeakScan(unittest.TestCase):
    PATTERNS = [(n, re.compile(p)) for n, p in leak_scan.GENERIC.items()]

    def test_flags_home_paths_and_tokens(self):
        found = leak_scan.scan_text("f", "see /Users/you/x\ntoken ghp_" + "a" * 30, self.PATTERNS, [])
        self.assertEqual(found, ["f:1: home-path", "f:2: github-token"])

    def test_a_pattern_may_start_with_a_hash(self):
        self.assertFalse(leak_scan.is_comment("#\\d{3,}\\b"))
        self.assertTrue(leak_scan.is_comment("# private terms"))
        self.assertTrue(leak_scan.is_comment("#"))

    def test_allowlist_must_cover_the_match(self):
        allow = [re.compile(r"[A-Za-z0-9._%+-]+@example\.invalid")]
        self.assertEqual(leak_scan.scan_text("f", "eval@example.invalid", self.PATTERNS, allow), [])
        real = "real" + "@" + "corp.io"  # built at runtime so this file passes the scan itself
        self.assertEqual(leak_scan.scan_text("f", f"eval@example.invalid and {real}", self.PATTERNS, allow), ["f:1: email"])


if __name__ == "__main__":
    unittest.main()
