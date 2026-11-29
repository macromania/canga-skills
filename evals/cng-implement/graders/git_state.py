#!/usr/bin/env python3
"""Check the work was committed and pushed: new commits, a clean tree, and HEAD on a branch on origin.

Pushing a feature branch counts: cng-implement says to push, not to push to main. Python's __pycache__
folders, which running the gate leaves behind, don't count as uncommitted work."""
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
dirty = [ln for ln in git("status", "--porcelain").splitlines()
         if "__pycache__/" not in ln and not ln.rstrip().endswith(".pyc")]
if dirty:
    problems.append(f"uncommitted changes left behind: {dirty[:5]}")
pushed = {ln.split("\t")[0] for ln in git("ls-remote", "origin", "refs/heads/*").splitlines() if ln}
if git("rev-parse", "HEAD") not in pushed:
    problems.append("HEAD is not on any branch on origin")
for p in problems:
    print(f"FAIL {p}")
print(f"OK {new} commit(s), clean, pushed" if not problems else "")
sys.exit(1 if problems else 0)
