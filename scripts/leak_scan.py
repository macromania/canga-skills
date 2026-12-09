#!/usr/bin/env python3
"""Scan the repository for private data before it is committed or published.

Two kinds of pattern apply:

- Generic patterns, committed below: home-directory paths, session temp paths,
  email addresses, and the shapes of common tokens and private keys.
- Private patterns, never committed: one regular expression per line, read from
  the gitignored file `.leak-patterns` or the LEAK_PATTERNS environment variable
  (a CI secret). Lines that are `#` alone or start with `# ` are comments, so a
  pattern may itself begin with `#`. They name private products, people and places, so committing
  them would leak the very terms they guard.

`scripts/leak-allow.txt` lists regular expressions for matches that are fine,
such as the public install line `npx skills add macromania/canga-skills`.

Findings print as file:line plus a pattern label, never the matched text, so a
CI log does not repeat what it found. `--history` also scans commit messages.

Exit status: 0 when clean, 1 when anything matched.
"""

from __future__ import annotations

import argparse
import os
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
GENERIC = {
    "home-path": r"/(?:Users|home)/[A-Za-z0-9._-]+|\.claude/projects/-(?:Users|home)-",
    "session-temp-path": (r"/private/tmp/claude-\d+|/\.copilot/session-state/[0-9a-f-]{8,}|<claude-tmp>/[0-9a-f-]{8,}"
                          r"|\.claude/projects/[^/\s\"'\\]+/[0-9a-f-]{8,}"),
    "machine-temp-path": (r"/var/folders/\w{2}/\w{20,}|-(?:private-)?var-folders-\w{2}-[\w-]{20,}"
                          r"|cmux-cli-shims/[0-9A-Fa-f]{8}-"),
    "email": r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}",
    "github-token": r"\bgh[pousr]_[A-Za-z0-9]{20,}|\bgithub_pat_[A-Za-z0-9_]{20,}",
    "api-key": r"\bsk-(?:ant-)?[A-Za-z0-9_-]{20,}|\bxox[abposr]-[A-Za-z0-9-]{10,}|\bAKIA[0-9A-Z]{16}\b",
    "private-key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "jwt": r"\beyJ[\w-]{10,}\.[\w-]{10,}\.[\w-]{10,}",
}
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".ruff_cache"}
SKIP_TOP = {"results"}  # raw eval output; the published evals/<skill>/results/ are scanned
SKIP_FILES = {".leak-patterns"}


def is_comment(line: str) -> bool:
    """A comment is '#' alone or '# ' plus text; a pattern may itself start with '#', such as '#\\d{3,}'."""
    stripped = line.strip()
    return stripped == "#" or stripped.startswith("# ")


def load_private_patterns() -> list[str]:
    env = os.environ.get("LEAK_PATTERNS", "")
    local = ROOT / ".leak-patterns"
    text = env if env.strip() else (local.read_text() if local.is_file() else "")
    return [line.strip() for line in text.splitlines() if line.strip() and not is_comment(line)]


def load_allow() -> list[re.Pattern]:
    path = ROOT / "scripts" / "leak-allow.txt"
    if not path.is_file():
        return []
    return [re.compile(l.strip()) for l in path.read_text().splitlines() if l.strip() and not is_comment(l)]


def tracked_files() -> list[pathlib.Path]:
    try:
        out = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
        files = [ROOT / l for l in out.splitlines() if l]
    except (subprocess.CalledProcessError, FileNotFoundError):
        files = [p for p in ROOT.rglob("*") if p.is_file()]
    return [p for p in files if p.is_file() and p.name not in SKIP_FILES
            and not (set(p.relative_to(ROOT).parts) & SKIP_DIRS) and p.relative_to(ROOT).parts[0] not in SKIP_TOP]


def scan_text(label: str, text: str, patterns: list[tuple[str, re.Pattern]], allow: list[re.Pattern]) -> list[str]:
    findings = []
    for lineno, line in enumerate(text.splitlines(), 1):
        allowed_spans = [am.span() for a in allow for am in a.finditer(line)]
        for name, pat in patterns:
            hit = next((m for m in pat.finditer(line)
                        if not any(s <= m.start() and m.end() <= e for s, e in allowed_spans)), None)
            if hit:
                findings.append(f"{label}:{lineno}: {name}")
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--history", action="store_true", help="also scan every commit message")
    parser.add_argument("--require-private", action="store_true", help="fail when no private patterns are configured")
    args = parser.parse_args(argv)

    private = load_private_patterns()
    if not private:
        msg = "leak_scan: no private patterns (.leak-patterns or LEAK_PATTERNS); only generic patterns apply"
        if args.require_private:
            print(f"ERROR {msg}")
            return 1
        print(f"WARNING {msg}")
    patterns = [(n, re.compile(p)) for n, p in GENERIC.items()]
    patterns += [(f"private-pattern-{i + 1}", re.compile(p, re.IGNORECASE)) for i, p in enumerate(private)]
    allow = load_allow()

    findings: list[str] = []
    files = tracked_files()
    for path in files:
        try:
            text = path.read_text()
        except (UnicodeDecodeError, OSError):
            continue
        findings += scan_text(str(path.relative_to(ROOT)), text, patterns, allow)
    if args.history:
        try:
            log = subprocess.run(["git", "log", "--all", "--format=commit %H%n%B"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
            findings += scan_text("git-log", log, patterns, allow)
        except (subprocess.CalledProcessError, FileNotFoundError):
            pass
    for f in findings:
        print(f"LEAK {f}")
    print(f"leak_scan: {len(files)} file(s), {len(findings)} finding(s)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
