"""A cng-orchestrate adapter for <NAME>, a terminal multiplexer with no bundled adapter.

Copy this file into the run folder as mux/<name>.py, fill in every method from <NAME>'s own `--help` and
documentation, and prove it with `orch.py --dir <run> mux check --adapter mux/<name>.py`. The user approves it
in the preflight question (references/preflight.md step 10); only then do `multiplexer` and
`multiplexer_sha256` go in the config. references/multiplexers.md describes the contract.

Rules every method keeps:
- Pass every value as its own argv item through `self.run([...])`; never build a shell string.
- `name` and `description` come from issue titles, which other people write. If <NAME> expands
  formats or runs commands in names, folders or labels (tmux runs `#(...)`), escape them so they stay
  plain text.
- An id must name the same target for the whole run. If <NAME> reuses ids after a restart, add what
  tells two of its servers apart to the id, as the tmux adapter adds the server's pid.
- `paste` sends the text as one paste, bracketed if the multiplexer can, with no Enter. If <NAME> can paste
  and press Enter in one call, override `submit` instead, as the herdr adapter does.
- `list` raises when <NAME> can't be read, and returns {} only when no target is alive.
- `capture` returns plain text without ANSI escapes, or None when the screen can't be read.
- Don't add guards here: `Mux` already refuses malformed targets and the orchestrator's own pane, strips
  control characters, and presses Enter once.
"""

import os
import re
import shutil

from mux import Mux, MuxError, last_lines  # noqa: F401  orch.py puts scripts/ on the import path


class Adapter(Mux):
    name = "<name>"
    binary = "<binary>"
    id_re = re.compile(r"<what a target id looks like, e.g. \d+>")

    def cli(self, *args, check=True, input=None):
        return self.run([self.binary, *args], check=check, input=input)

    def available(self):
        if not shutil.which(self.binary):
            return False, f"{self.binary} is not installed"
        raise NotImplementedError("ask the server for something cheap, such as its target list")

    def self_id(self):
        return os.environ.get("<THE ENV VAR THAT HOLDS THE CURRENT PANE ID>") or None

    def list(self):
        raise NotImplementedError("{id: {'ref': short label, 'name': name}} for every live target")

    def create(self, name, description, cwd):
        raise NotImplementedError("open a target with a shell in cwd, without taking focus; return (ref, id)")

    def close_target(self, target):
        raise NotImplementedError("close it; return (ok, error text)")

    def paste(self, target, text):
        raise NotImplementedError("paste text as one paste, with no Enter")

    def press(self, target, key, check=True):
        raise NotImplementedError("press 'Enter' or 'Escape'")

    def capture(self, target, lines):
        raise NotImplementedError("the last `lines` lines as plain text, or None when unreadable")
