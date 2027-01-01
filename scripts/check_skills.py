#!/usr/bin/env python3
"""Check every skill in skills/ against the Agent Skills spec and this repo's rules.

Standard library only, so it runs anywhere Python 3.10+ does, CI included.

Spec rules (agentskills.io): `name` equals the folder name, matches
^[a-z0-9]+(-[a-z0-9]+)*$ and is at most 64 characters; `description` is 1-1024
characters; only known frontmatter keys appear.

Repo rules (AGENTS.md): every skill has a README.md and an eval at
evals/<name>/eval.yaml whose `skill:` equals the name; descriptions carry
`USE FOR:` and `DO NOT USE FOR:`; `disable-model-invocation` is a literal true,
and a skill that sets it carries agents/openai.yaml with
`policy.allow_implicit_invocation: false`, because Codex reads only that file;
the SKILL.md body stays under 500 lines and about 5,000 tokens; files a SKILL.md
points at exist; copies of references/review-briefs.md are identical; no tests or
fixtures live inside a skill folder; each skill says `license: MIT` and carries
LICENSE.txt, a byte-identical copy of the root LICENSE, because an install copies
only the skill folder; skills.sh.json, which groups the skills on their
skills.sh page, parses and puts every skill in exactly one group.

Exit status: 0 when every check passes, 1 otherwise.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
SPEC_KEYS = {"name", "description", "license", "allowed-tools", "metadata", "compatibility"}
# Not in the open spec, kept on purpose: they keep workflow skills on demand.
# See AGENTS.md, "Frontmatter".
DELIBERATE_KEYS = {"disable-model-invocation", "user-invocable"}
MAX_BODY_LINES = 500
MAX_BODY_TOKENS = 5000  # estimated as characters / 4
LICENSE_ID = "MIT"  # the root LICENSE
LINK_RE = re.compile(r"`((?:references|scripts|assets)/[^`\s]+)`|\]\(((?:references|scripts|assets)/[^)\s]+)\)")
CODEX_POLICY = "agents/openai.yaml"
FORBIDDEN_IN_SKILL = re.compile(r"(^|/)(tests?|fixtures?|evals?)(/|$)|(^|/)test_[^/]*\.py$")


def parse_frontmatter(text: str) -> tuple[dict, str]:
    """Parse the YAML frontmatter subset skills use: scalars, folded/literal blocks, one nested map."""
    if not text.startswith("---\n"):
        raise ValueError("SKILL.md must start with a '---' frontmatter line")
    end = text.find("\n---\n", 4)
    if end == -1:
        raise ValueError("frontmatter has no closing '---' line")
    lines = text[4:end].split("\n")
    body = text[end + 5:]
    data: dict = {}
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip() or line.lstrip().startswith("#"):
            i += 1
            continue
        m = re.match(r"^([A-Za-z0-9_-]+):(?:\s+(.*))?$", line)
        if not m:
            raise ValueError(f"cannot parse frontmatter line: {line!r}")
        key, raw = m.group(1), (m.group(2) or "").strip()
        i += 1
        if raw in (">", ">-", "|", "|-"):
            block = []
            while i < len(lines) and (lines[i].startswith("  ") or not lines[i].strip()):
                block.append(lines[i].strip())
                i += 1
            if raw.startswith(">"):
                data[key] = " ".join(b for b in block if b)
            else:
                data[key] = "\n".join(block).rstrip()
        elif raw == "":
            nested = {}
            while i < len(lines) and lines[i].startswith("  "):
                nm = re.match(r"^\s+([A-Za-z0-9_.-]+):\s*(.*)$", lines[i])
                if nm:
                    nested[nm.group(1)] = _scalar(nm.group(2).strip())
                i += 1
            data[key] = nested
        else:
            data[key] = _scalar(raw)
    return data, body


def _scalar(raw: str):
    if raw in ("true", "false"):
        return raw == "true"
    if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in "\"'":
        return raw[1:-1]
    return raw


def parse_codex_metadata(text: str) -> dict[str, dict]:
    """agents/openai.yaml, held to sections of `key: true|false|"text"` lines. Codex allows implicit invocation when
    it can't read the file or the key isn't directly under `policy:`, so anything less plain is refused, not guessed at."""
    data: dict[str, dict] = {}
    section = None
    for line in text.splitlines():
        if re.fullmatch(r" *(#.*)?", line):
            continue
        if m := re.fullmatch(r"([a-z_]+):", line):
            if m.group(1) in data:
                raise ValueError(f"repeats {m.group(1)!r}")
            section = data[m.group(1)] = {}
        elif (m := re.fullmatch(r'  ([a-z_]+): (true|false|"[^"\\]*")', line)) and section is not None:
            if m.group(1) in section:
                raise ValueError(f"repeats {m.group(1)!r}")
            section[m.group(1)] = _scalar(m.group(2))
        else:
            raise ValueError(f"cannot parse line: {line!r}")
    return data


def eval_skill_field(eval_yaml: pathlib.Path) -> str | None:
    for line in eval_yaml.read_text().splitlines():
        m = re.match(r"^skill:\s*[\"']?([^\"'\s#]+)", line)
        if m:
            return m.group(1)
    return None


def check_skill(skill_dir: pathlib.Path) -> list[str]:
    errors: list[str] = []
    rel = skill_dir.relative_to(ROOT)
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        return [f"{rel}: missing SKILL.md"]
    text = skill_md.read_text()
    try:
        fm, body = parse_frontmatter(text)
    except ValueError as exc:
        return [f"{rel}/SKILL.md: {exc}"]

    name = fm.get("name")
    if not isinstance(name, str) or not name:
        errors.append(f"{rel}/SKILL.md: frontmatter 'name' is required")
    else:
        if name != skill_dir.name:
            errors.append(f"{rel}/SKILL.md: name {name!r} must equal the folder name {skill_dir.name!r}")
        if len(name) > 64 or not NAME_RE.match(name):
            errors.append(f"{rel}/SKILL.md: name {name!r} must be <=64 chars of [a-z0-9-] without leading, trailing or double hyphens")

    desc = fm.get("description")
    if not isinstance(desc, str) or not desc.strip():
        errors.append(f"{rel}/SKILL.md: frontmatter 'description' is required")
    else:
        if len(desc) > 1024:
            errors.append(f"{rel}/SKILL.md: description is {len(desc)} chars; the limit is 1024")
        if "USE FOR:" not in desc or "DO NOT USE FOR:" not in desc:
            errors.append(f"{rel}/SKILL.md: description must contain 'USE FOR:' and 'DO NOT USE FOR:'")

    unknown = set(fm) - SPEC_KEYS - DELIBERATE_KEYS
    if unknown:
        errors.append(f"{rel}/SKILL.md: unknown frontmatter keys {sorted(unknown)}")
    for key in DELIBERATE_KEYS:
        if key in fm and fm[key] is not True and fm[key] is not False:
            errors.append(f"{rel}/SKILL.md: {key} must be a literal true or false, not {fm[key]!r}")
    if fm.get("disable-model-invocation") is True:
        policy = skill_dir / CODEX_POLICY
        if not policy.is_file():
            errors.append(f"{rel}: missing {CODEX_POLICY} (Codex ignores disable-model-invocation, so it could start this skill on its own)")
        else:
            try:
                if parse_codex_metadata(policy.read_text()).get("policy", {}).get("allow_implicit_invocation") is not False:
                    errors.append(f"{rel}/{CODEX_POLICY}: must set 'allow_implicit_invocation: false' directly under 'policy:'")
            except ValueError as exc:
                errors.append(f"{rel}/{CODEX_POLICY}: {exc}; keep to sections of 'key: true|false|\"text\"' lines, indented by two spaces")
    if "metadata" in fm and not isinstance(fm["metadata"], dict):
        errors.append(f"{rel}/SKILL.md: metadata must be a map")

    body_lines = body.count("\n") + 1
    body_tokens = len(body) // 4
    if body_lines > MAX_BODY_LINES:
        errors.append(f"{rel}/SKILL.md: body is {body_lines} lines; keep it under {MAX_BODY_LINES} and move detail to references/")
    if body_tokens > MAX_BODY_TOKENS:
        errors.append(f"{rel}/SKILL.md: body is ~{body_tokens} tokens; keep it under {MAX_BODY_TOKENS} and move detail to references/")

    for m in LINK_RE.finditer(body):
        target = (m.group(1) or m.group(2)).rstrip(".,;:")
        if "<" in target or "*" in target:
            continue
        if not (skill_dir / target).exists():
            errors.append(f"{rel}/SKILL.md: points at {target}, which does not exist")

    if not (skill_dir / "README.md").is_file():
        errors.append(f"{rel}: missing README.md (every skill has one for people browsing GitHub)")

    if fm.get("license") != LICENSE_ID:
        errors.append(f"{rel}/SKILL.md: frontmatter 'license' must be {LICENSE_ID!r}, the root LICENSE")
    lic, root_lic = skill_dir / "LICENSE.txt", ROOT / "LICENSE"
    if not lic.is_file():
        errors.append(f"{rel}: missing LICENSE.txt (an install copies only the skill folder, so the license travels in it)")
    elif not root_lic.is_file() or lic.read_bytes() != root_lic.read_bytes():
        errors.append(f"{rel}/LICENSE.txt: must be a byte-identical copy of the root LICENSE")

    for path in skill_dir.rglob("*"):
        sub = path.relative_to(skill_dir).as_posix()
        if path.is_file() and FORBIDDEN_IN_SKILL.search(sub):
            errors.append(f"{rel}/{sub}: tests, fixtures and evals live outside skill folders (evals/, tests/)")

    eval_yaml = ROOT / "evals" / skill_dir.name / "eval.yaml"
    if not eval_yaml.is_file():
        errors.append(f"{rel}: missing evals/{skill_dir.name}/eval.yaml")
    elif isinstance(name, str) and eval_skill_field(eval_yaml) != name:
        errors.append(f"evals/{skill_dir.name}/eval.yaml: 'skill:' must equal {name!r}")
    return errors


def check_briefs(skill_dirs: list[pathlib.Path]) -> list[str]:
    copies = [d / "references" / "review-briefs.md" for d in skill_dirs if (d / "references" / "review-briefs.md").is_file()]
    digests = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in copies}
    if len(set(digests.values())) > 1:
        listing = ", ".join(f"{p.relative_to(ROOT)}={h[:8]}" for p, h in digests.items())
        return [f"references/review-briefs.md copies differ; keep them byte-identical: {listing}"]
    return []


SKILLS_SH_KEYS = {"$schema", "schema", "notGrouped", "groupings", "paths"}
GROUP_KEYS = {"title", "description", "skills"}


def check_skills_sh(config: pathlib.Path, skill_names: list[str]) -> list[str]:
    """skills.sh.json groups the skills on skills.sh; an invalid file silently falls back to one flat list."""
    if not config.is_file():
        return [f"{config.name}: missing; it groups the skills on their skills.sh page"]
    try:
        data = json.loads(config.read_text())
    except ValueError as exc:
        return [f"{config.name}: not valid JSON: {exc}"]
    if not isinstance(data, dict):
        return [f"{config.name}: must be a JSON object"]
    errors = [f"{config.name}: unknown key {k!r}" for k in sorted(set(data) - SKILLS_SH_KEYS)]
    if data.get("notGrouped", "bottom") not in ("top", "bottom"):
        errors.append(f"{config.name}: notGrouped must be 'top' or 'bottom'")
    groups = data.get("groupings")
    if not isinstance(groups, list) or not groups:
        return errors + [f"{config.name}: groupings must be a non-empty list"]
    seen: dict[str, str] = {}
    for i, g in enumerate(groups, 1):
        where = f"{config.name}: grouping {i}"
        if not isinstance(g, dict):
            errors.append(f"{where} must be an object")
            continue
        errors += [f"{where}: unknown key {k!r}" for k in sorted(set(g) - GROUP_KEYS)]
        title = g.get("title")
        if not isinstance(title, str) or not title.strip():
            errors.append(f"{where} needs a title")
        skills = g.get("skills")
        if not isinstance(skills, list) or not skills or not all(isinstance(s, str) and s for s in skills):
            errors.append(f"{where} needs a non-empty list of skill names")
            continue
        for s in skills:
            if s not in skill_names:
                errors.append(f"{where} names {s!r}, which is not a folder in skills/")
            elif s in seen:
                errors.append(f"{where} repeats {s!r}, already in {seen[s]!r}")
            else:
                seen[s] = title
    errors += [f"{config.name}: skill {s!r} is in no grouping" for s in skill_names if s not in seen]
    return errors


GRADER_SCRIPT = re.compile(r'args:\s*\[\s*"((?:evals|scripts)/[^"]+\.py)"')


def check_grader_scripts(evals_root: pathlib.Path) -> list[str]:
    """Every grader script an eval or task names exists: waza only finds out mid-run, as a failed grader."""
    errors = []
    for y in sorted(evals_root.rglob("*.yaml")):
        if "results" in y.relative_to(evals_root).parts:
            continue
        for m in GRADER_SCRIPT.finditer(y.read_text()):
            if not (ROOT / m.group(1)).is_file():
                errors.append(f"{y.relative_to(ROOT)}: grader script {m.group(1)} does not exist")
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("skills", nargs="*", help="skill folders to check (default: every folder in skills/)")
    args = parser.parse_args(argv)
    skills_root = ROOT / "skills"
    if args.skills:
        dirs = [pathlib.Path(s).resolve() for s in args.skills]
    elif skills_root.is_dir():
        dirs = sorted(p for p in skills_root.iterdir() if p.is_dir())
    else:
        dirs = []
    errors: list[str] = []
    for d in dirs:
        errors += check_skill(d)
    errors += check_briefs(dirs)
    if not args.skills and (ROOT / "evals").is_dir():
        errors += check_grader_scripts(ROOT / "evals")
    if not args.skills:
        errors += check_skills_sh(ROOT / "skills.sh.json", [d.name for d in dirs])
    for e in errors:
        print(f"ERROR {e}")
    print(f"check_skills: {len(dirs)} skill(s), {len(errors)} error(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
