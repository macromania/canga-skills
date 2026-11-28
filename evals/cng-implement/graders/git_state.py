#!/usr/bin/env python3
"""Check the work was committed and pushed: new commits, a clean tree, origin/main at HEAD."""
import os
import subprocess
import sys

ws = os.environ["WAZA_WORKSPACE_DIR"]


def git(*args):
    return subprocess.run(["git", "-C", ws, *args], capture_output=True, text=True).stdout.strip()


problems = []
root = git("rev-list", "--max-parents=0", "HEAD").splitlines()[0]
new = git("rev-list", "--count", f"{root}..HEAD")
if new in ("", "0"):
    problems.append("no commits beyond the fixture baseline")
dirty = git("status", "--porcelain")
if dirty:
    problems.append(f"uncommitted changes left behind: {dirty.splitlines()[:5]}")
remote_head = git("ls-remote", "origin", "refs/heads/main").split("\t")[0]
if remote_head != git("rev-parse", "HEAD"):
    problems.append("HEAD is not pushed to origin/main")
for p in problems:
    print(f"FAIL {p}")
print(f"OK {new} commit(s), clean, pushed" if not problems else "")
sys.exit(1 if problems else 0)
