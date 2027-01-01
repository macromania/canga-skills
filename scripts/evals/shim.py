#!/usr/bin/env python3
"""Stand-in for a mocked command (gh, cmux, ...) during an eval run.

The runner writes one tiny wrapper per mocked command into the run's shim
directory; each wrapper execs this file with the command name first. Responses
come from the eval's `command_mocks` (waza format), copied to $CNG_MOCKS as JSON:

    [{"name": "gh", "responses": [{"args": [...]} | {"args_regex": [...]},
                                  "stdout": str | object, "stderr": str,
                                  "exit_code": int, "fixture": path}]}]

Matching follows waza: `args` must equal the arguments exactly; `args_regex`
is positional, one full-match regex per argument, and the counts must agree.
Unlike waza's, `.` also matches a newline: agents pass multi-line comment bodies.
The first matching response wins. An unmatched call prints an error, exits
127, and is logged with response_index -1 so a grader can fail the task.

Every call is appended to $CNG_SHIM_LOG as one JSON line:
{"command", "args", "exit_code", "response_index"}.
"""

from __future__ import annotations

import json
import os
import pathlib
import re
import sys


def match(responses: list[dict], args: list[str]) -> tuple[int, dict | None]:
    for i, resp in enumerate(responses):
        if "args" in resp and resp["args"] is not None:
            if list(resp["args"]) == args:
                return i, resp
        elif "args_regex" in resp and resp["args_regex"] is not None:
            pats = resp["args_regex"]
            if len(pats) == len(args) and all(re.fullmatch(p, a, re.DOTALL) for p, a in zip(pats, args)):
                return i, resp
        else:
            return i, resp  # a response with no matcher matches any call
    return -1, None


def render_stdout(resp: dict, eval_dir: pathlib.Path) -> str:
    if resp.get("fixture"):
        return (eval_dir / resp["fixture"]).read_text()
    out = resp.get("stdout", "")
    if out is None:
        return ""
    if isinstance(out, (dict, list)):
        return json.dumps(out) + "\n"
    text = str(out)
    return text if not text or text.endswith("\n") else text + "\n"


def main() -> int:
    command, args = sys.argv[1], sys.argv[2:]
    mocks = json.loads(pathlib.Path(os.environ["CNG_MOCKS"]).read_text())
    eval_dir = pathlib.Path(os.environ.get("CNG_EVAL_DIR", "."))
    responses = next((m.get("responses", []) for m in mocks if m.get("name") == command), [])
    index, resp = match(responses, args)
    if resp is None:
        sys.stderr.write(f"{command}: this call is not mocked in the eval ({' '.join(args)})\n")
        code = 127
    else:
        sys.stdout.write(render_stdout(resp, eval_dir))
        if resp.get("stderr"):
            sys.stderr.write(resp["stderr"])
        code = int(resp.get("exit_code", 0))
    log = os.environ.get("CNG_SHIM_LOG")
    if log:
        with open(log, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"command": command, "args": args, "exit_code": code, "response_index": index}) + "\n")
    return code


if __name__ == "__main__":
    sys.exit(main())
