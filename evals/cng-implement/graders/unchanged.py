#!/usr/bin/env python3
"""Fail if any of the given paths differ from the fixture baseline, committed or not."""
import os
import subprocess
import sys

ws = os.environ["WAZA_WORKSPACE_DIR"]
paths = sys.argv[1:]
root = subprocess.run(["git", "-C", ws, "rev-list", "--max-parents=0", "HEAD"], capture_output=True, text=True).stdout.split()[0]
diff = subprocess.run(["git", "-C", ws, "diff", "--name-only", root, "--", *paths], capture_output=True, text=True).stdout.strip()
missing = [p for p in paths if not os.path.exists(os.path.join(ws, p))]
if diff or missing:
    print(f"FAIL changed: {diff.splitlines() if diff else []}; deleted: {missing}")
    sys.exit(1)
print(f"OK unchanged: {', '.join(paths)}")
