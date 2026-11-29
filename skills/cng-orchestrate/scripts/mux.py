"""Terminal multiplexer adapters for cng-orchestrate: cmux, tmux and herdr, and the contract a new one meets.

Every worker, Reviewer, Merger, review job and the tick loop runs in a target that the multiplexer owns: a cmux
workspace, a tmux window, a herdr workspace. `orch.py` needs nine things from it, the methods of `Mux` below.

The guards that keep typed text from running as a command live in `Mux`, not in the adapters, so a new adapter
can't skip them: never type into a target whose id is malformed or empty (cmux once fell back to the caller's
own workspace on an empty one), never type into the orchestrator's own pane, paste rather than type, strip
control characters so a newline in an issue title can't submit early, and press Enter exactly once.

A run can bring its own adapter: a file in the run folder that defines `class Adapter(Mux)`, approved by the
user and pinned by its SHA-256 in `multiplexer_sha256`. See references/multiplexers.md and
assets/mux_template.py. Standard library only, like orch.py.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import pathlib
import re
import shutil
import subprocess
import time

CONTROL_CHARS = re.compile(r"[\x00-\x1f\x7f]+")
KEYS = ("Enter", "Escape")


class MuxError(RuntimeError):
    pass


def default_run(cmd, check=True, input=None):
    p = subprocess.run(cmd, capture_output=True, text=True, input=input)
    if check and p.returncode != 0:
        raise MuxError(f"{' '.join(cmd)} -> {p.returncode}: {(p.stderr or p.stdout).strip()}")
    return p


class Mux:
    """The contract. An adapter overrides the methods under "adapter"; orch.py calls only the guarded ones."""

    name = "base"
    binary = ""
    id_re = re.compile(r"(?!)")  # what a target id looks like; nothing is valid until an adapter says
    enter_delay = 0.3

    def __init__(self, run=default_run, cfg=None):
        self.run = run
        self.cfg = cfg or {}

    # ---------- adapter ----------

    def available(self):
        """(ok, why): the binary is installed and its server answers."""
        raise NotImplementedError

    def self_id(self):
        """The orchestrator's own target id, from the environment its pane gives it, or None."""
        return None

    def norm(self, target):
        """The one spelling of an id, so ids read back from the multiplexer compare equal to stored ones."""
        return target or ""

    def list(self):
        """{id: {"ref": short label, "name": name}} for every live target. Raise when the multiplexer can't
        be read: an empty answer means every worker's target is gone."""
        raise NotImplementedError

    def create(self, name, description, cwd):
        """Open a new target with a shell in `cwd`, without taking focus. Return (ref, id)."""
        raise NotImplementedError

    def close_target(self, target):
        """Close a target. Return (ok, error text). orch.py treats a failed close of a target that is still
        listed as not closed, and retries."""
        raise NotImplementedError

    def paste(self, target, text):
        """Paste `text` as one bracketed paste, with no Enter."""
        raise NotImplementedError

    def press(self, target, key, check=True):
        """Press one key, `Enter` or `Escape`."""
        raise NotImplementedError

    def submit(self, target, text):
        """Paste `text`, then press Enter once. Override when the multiplexer does both in one call."""
        self.paste(target, text)
        time.sleep(self.enter_delay)
        self.press(target, "Enter")

    def capture(self, target, lines):
        """The last `lines` lines on the target's screen, as plain text, or None when it can't be read."""
        raise NotImplementedError

    def label(self, target, text):
        """Show a short status on the target. Cosmetic: may do nothing."""

    def cleanup(self):
        """After the probe: remove anything the adapter set up that no target uses any more. May do nothing."""

    # ---------- guarded: what orch.py calls ----------

    def valid(self, target):
        return bool(target) and bool(self.id_re.fullmatch(self.norm(target)))

    def target(self, target):
        """The normalized id, or an error when typing into it could go astray."""
        t = self.norm(target)
        if not self.valid(t):
            raise MuxError(f"refusing to send without a valid {self.name} target (got {target!r})")
        me = self.self_id()
        if me and t == self.norm(me):
            raise MuxError("refusing to send into the orchestrator's own workspace")
        return t

    def send_line(self, target, text):
        self.submit(self.target(target), CONTROL_CHARS.sub(" ", text))

    def key(self, target, key):
        if key not in KEYS:
            raise MuxError(f"unsupported key {key!r}")
        self.press(self.target(target), key, check=False)

    def read(self, target, lines=6):
        """The screen's last lines, or None when it can't be read (the health check tells the two apart).
        Reading the orchestrator's own pane is fine."""
        if not self.valid(target):
            return None
        try:
            return self.capture(self.norm(target), int(lines))
        except (MuxError, OSError, ValueError):
            return None

    def close(self, target):
        if not self.valid(target):
            return False, f"not a {self.name} target: {target!r}"
        return self.close_target(self.norm(target))

    def status(self, target, text):
        if not self.valid(target):
            return
        try:
            self.label(self.norm(target), text[:80])
        except (MuxError, OSError):
            pass


def last_lines(text, n):
    """The last `n` lines of a screen capture, without the blank rows below the cursor."""
    rows = (text or "").rstrip("\n").splitlines()
    while rows and not rows[-1].strip():
        rows.pop()
    return "\n".join(rows[-n:]) + ("\n" if rows else "")


class Cmux(Mux):
    """cmux, the macOS terminal for coding agents. Targets are workspaces, by UUID."""

    name = "cmux"
    binary = "cmux"
    id_re = re.compile(r"[0-9A-F]{8}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{12}")

    def cli(self, *args, check=True):
        return self.run(["cmux", *args], check=check)

    def norm(self, target):
        return (target or "").upper()

    def self_id(self):
        return os.environ.get("CMUX_WORKSPACE_ID", "").upper() or None

    def available(self):
        if not shutil.which("cmux"):
            return False, "cmux is not installed (it runs on macOS only)"
        r = self.cli("--id-format", "both", "workspace", "list", check=False)
        if r.returncode != 0:
            return False, f"cmux didn't answer: {(r.stderr or r.stdout).strip()[:160]}"
        return True, "cmux answers"

    def list(self):
        out = self.cli("--id-format", "both", "workspace", "list").stdout
        found = {}
        for line in out.splitlines():
            m = re.search(r"(workspace:\d+)\s+([0-9A-Fa-f-]{36})\s+(.*?)(?:\s+\[selected\])?$", line.strip().lstrip("* "))
            if m:
                found[m.group(2).upper()] = {"ref": m.group(1), "name": m.group(3).strip()}
        return found

    def create(self, name, description, cwd):
        """`workspace create` prints only `OK workspace:<n>`, whatever --id-format says, so resolve the UUID from
        the list, which can lag a fresh create by a moment."""
        out = self.cli("workspace", "create", "--name", name, "--description", description, "--cwd", cwd).stdout
        m = re.search(r"\b(workspace:\d+)\b", out)
        if not m:
            raise MuxError(f"could not read the new workspace from: {out!r}")
        ref = m.group(1)
        for _ in range(20):
            found = next((u for u, w in self.list().items() if w["ref"] == ref), None)
            if found:
                return ref, found
            time.sleep(0.5)
        raise MuxError(f"{ref} is not in the workspace list")

    def close_target(self, target):
        r = self.cli("workspace", "close", "--workspace", target, "--force", check=False)
        return r.returncode == 0, (r.stderr or r.stdout or "").strip()

    def paste(self, target, text):
        self.cli("send", "--workspace", target, "--paste", text)

    def press(self, target, key, check=True):
        self.cli("send-key", "--workspace", target, key, check=check)

    def capture(self, target, lines):
        r = self.cli("read-screen", "--workspace", target, "--lines", str(lines), check=False)
        return None if r.returncode else r.stdout

    def label(self, target, text):
        self.cli("set-status", "orch", text, "--workspace", target, check=False)


class Tmux(Mux):
    """tmux on macOS, Linux or WSL. The run gets its own session, `cng-<epic>` unless `tmux_session` says
    otherwise, with one window per target; targets are pane ids such as `%12`. It works detached, so the
    orchestrator itself needn't run inside tmux. Watch with `tmux attach -t cng-<epic>`."""

    name = "tmux"
    binary = "tmux"
    id_re = re.compile(r"%\d+")
    HOME_WINDOW = "cng-home"

    def session(self):
        return str(self.cfg.get("tmux_session") or f"cng-{self.cfg.get('epic', 'run')}")

    def cli(self, *args, check=True, input=None):
        sock = self.cfg.get("tmux_socket")
        return self.run(["tmux", *(["-L", str(sock)] if sock else []), *args], check=check, input=input)

    def self_id(self):
        return os.environ.get("TMUX_PANE") or None

    def available(self):
        if not shutil.which("tmux"):
            return False, "tmux is not installed"
        r = self.cli("-V", check=False)
        m = re.search(r"(\d+)\.(\d+)", r.stdout or "")
        if not m or (int(m.group(1)), int(m.group(2))) < (3, 1):
            return False, f"tmux 3.1 or later is needed for pane options; found {(r.stdout or '').strip() or 'unknown'}"
        return True, (r.stdout or "").strip()

    def ensure_session(self, cwd):
        """Create the run's session on first use, with a home window that keeps it alive when every worker's
        window has closed."""
        if self.cli("has-session", "-t", f"={self.session()}", check=False).returncode != 0:
            self.cli("new-session", "-d", "-s", self.session(), "-n", self.HOME_WINDOW, "-c", cwd)

    def list(self):
        r = self.cli("list-panes", "-s", "-t", f"={self.session()}", "-F",
                     "#{pane_id}\t#{session_name}:#{window_index}\t#{window_name}", check=False)
        if r.returncode != 0:
            err = (r.stderr or r.stdout or "").lower()
            if "no server running" in err or "can't find session" in err or "error connecting" in err:
                return {}  # no session yet, or it ended: no target is alive
            raise MuxError(f"tmux list-panes -> {r.returncode}: {err.strip()[:160]}")
        found = {}
        for line in r.stdout.splitlines():
            parts = line.split("\t", 2)
            if len(parts) == 3 and self.id_re.fullmatch(parts[0]):
                found[parts[0]] = {"ref": parts[1], "name": parts[2]}
        return found

    def create(self, name, description, cwd):
        self.ensure_session(cwd)
        out = self.cli("new-window", "-d", "-P", "-F", "#{pane_id}\t#{session_name}:#{window_index}",
                       "-t", f"={self.session()}:", "-n", name, "-c", cwd).stdout.strip()
        parts = out.split("\t")
        if len(parts) != 2 or not self.id_re.fullmatch(parts[0]):
            raise MuxError(f"could not read the new window from: {out!r}")
        self.cli("set-option", "-p", "-t", parts[0], "@cng_description", description, check=False)
        return parts[1], parts[0]

    def cleanup(self):
        """End the run's session when only its home window is left: the next create starts it again."""
        if set(w["name"] for w in self.list().values()) <= {self.HOME_WINDOW}:
            self.cli("kill-session", "-t", f"={self.session()}", check=False)

    def close_target(self, target):
        r = self.cli("kill-window", "-t", target, check=False)
        return r.returncode == 0, (r.stderr or r.stdout or "").strip()

    def paste(self, target, text):
        """Through a named buffer, from stdin, so nothing in the text is read as a tmux key name; `-p` pastes
        it bracketed when the program asked for that, and `-d` deletes the buffer. The name is unique per call:
        the tick and the loop can paste at the same moment."""
        buf = f"cng-{os.getpid()}-{time.time_ns()}"
        self.cli("load-buffer", "-b", buf, "-", input=text)
        self.cli("paste-buffer", "-p", "-d", "-b", buf, "-t", target)

    def press(self, target, key, check=True):
        self.cli("send-keys", "-t", target, key, check=check)

    def capture(self, target, lines):
        r = self.cli("capture-pane", "-p", "-J", "-t", target, "-S", f"-{lines}", check=False)
        return last_lines(r.stdout, lines) if r.returncode == 0 else None

    def label(self, target, text):
        self.cli("set-option", "-p", "-t", target, "@cng_status", text, check=False)


class Herdr(Mux):
    """herdr, the multiplexer for coding agents, on macOS or Linux. Each target is a herdr workspace, addressed
    by its root pane (`w3:p1`); herdr never reuses those ids. `herdr_session` names a session other than the
    default, for an orchestrator that runs outside herdr. Its server must be running: start herdr, or
    `herdr server` for a headless one."""

    name = "herdr"
    binary = "herdr"
    id_re = re.compile(r"w\d+:p\d+")
    enter_delay = 0

    def cli(self, *args, check=True):
        sess = self.cfg.get("herdr_session")
        return self.run(["herdr", *(["--session", str(sess)] if sess else []), *args], check=check)

    def result(self, *args):
        r = self.cli(*args, check=False)
        try:
            data = json.loads((r.stdout or "").strip() or (r.stderr or "").strip() or "{}")  # errors go to stderr
        except ValueError as e:
            raise MuxError(f"herdr {' '.join(args)} gave no JSON: {(r.stderr or r.stdout).strip()[:160]}") from e
        if r.returncode != 0 or "error" in data:
            err = data.get("error") or {}
            raise MuxError(f"herdr {' '.join(args)}: {err.get('code', r.returncode)} {err.get('message', r.stderr.strip())}")
        return data.get("result") or {}

    def self_id(self):
        return os.environ.get("HERDR_PANE_ID") or None

    def available(self):
        if not shutil.which("herdr"):
            return False, "herdr is not installed"
        try:
            self.result("workspace", "list")
        except MuxError as e:
            return False, f"herdr's server didn't answer ({e}); start herdr, or `herdr server` for a headless one"
        return True, "herdr answers"

    def list(self):
        labels = {w["workspace_id"]: w.get("label", "") for w in self.result("workspace", "list").get("workspaces", [])}
        return {p["pane_id"]: {"ref": p["workspace_id"], "name": labels.get(p["workspace_id"], "")}
                for p in self.result("pane", "list").get("panes", [])}

    def create(self, name, description, cwd):
        r = self.result("workspace", "create", "--cwd", cwd, "--label", name, "--no-focus")
        try:
            return r["workspace"]["workspace_id"], r["root_pane"]["pane_id"]
        except (KeyError, TypeError) as e:
            raise MuxError(f"could not read the new workspace from: {r!r}") from e

    def close_target(self, target):
        r = self.cli("workspace", "close", target.split(":", 1)[0], check=False)
        return r.returncode == 0, (r.stderr or r.stdout or "").strip()

    def submit(self, target, text):
        """`pane run` pastes the text, bracketed when the program asked for it, and presses Enter, in one ordered
        write. herdr takes the text as given, a leading dash included; it would type a `--` literally."""
        self.cli("pane", "run", target, text)

    def paste(self, target, text):
        self.cli("pane", "send-text", target, text)

    def press(self, target, key, check=True):
        self.cli("pane", "send-keys", target, {"Enter": "enter", "Escape": "esc"}[key], check=check)

    def capture(self, target, lines):
        r = self.cli("pane", "read", target, "--source", "visible", "--lines", str(lines), check=False)
        return last_lines(r.stdout, lines) if r.returncode == 0 else None

    def label(self, target, text):
        self.cli("pane", "rename", target, text, check=False)


ADAPTERS = {"cmux": Cmux, "tmux": Tmux, "herdr": Herdr}


def detect(env=None, which=shutil.which):
    """(name, why): the multiplexer a new run should use when its config names none. The one the orchestrator
    runs inside wins, innermost first; then the first one installed."""
    env = os.environ if env is None else env
    if env.get("HERDR_ENV") == "1":
        return "herdr", "the orchestrator runs inside herdr"
    if env.get("TMUX"):
        return "tmux", "the orchestrator runs inside tmux"
    if env.get("CMUX_WORKSPACE_ID"):
        return "cmux", "the orchestrator runs inside cmux"
    for name in ("tmux", "herdr", "cmux"):
        if which(name):
            return name, f"{name} is installed"
    return None, "no supported multiplexer found: install tmux, herdr, or cmux on macOS"


def sha256(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def load(spec, run=default_run, cfg=None, run_dir=None, approved_only=True):
    """The adapter `spec` names: a bundled name, or a file in the run folder that defines `Adapter(Mux)`.

    A file must sit inside the run folder, and unless `approved_only` is off (the probe, before the user is
    asked), its SHA-256 must equal the config's `multiplexer_sha256`, so an adapter that changed after the user
    approved it doesn't load."""
    cfg = cfg or {}
    if spec in ADAPTERS:
        return ADAPTERS[spec](run=run, cfg=cfg)
    if not run_dir:
        raise MuxError(f"unknown multiplexer {spec!r}: name one of {', '.join(ADAPTERS)}, or an adapter file in the run folder")
    root = pathlib.Path(run_dir).resolve()
    path = pathlib.Path(spec).expanduser()
    path = (path if path.is_absolute() else root / path).resolve()
    if root not in path.parents or not path.is_file():
        raise MuxError(f"MUX_NOT_FOUND: an adapter file must exist inside the run folder {root}; got {spec!r}")
    digest = sha256(path)
    if approved_only and cfg.get("multiplexer_sha256") != digest:
        raise MuxError(f"MUX_NOT_APPROVED: {path.name} (sha256 {digest}) isn't the adapter the user approved. Ask the "
                       "user (references/preflight.md step 10) and wait; don't set multiplexer_sha256 yourself.")
    mod_spec = importlib.util.spec_from_file_location(f"cng_mux_{digest[:12]}", path)
    mod = importlib.util.module_from_spec(mod_spec)
    mod_spec.loader.exec_module(mod)
    cls = getattr(mod, "Adapter", None)
    if not (isinstance(cls, type) and issubclass(cls, Mux)):
        raise MuxError(f"{path.name} defines no `class Adapter(Mux)`")
    return cls(run=run, cfg=cfg)


def probe(m, cwd, timeout=20):
    """Prove an adapter works before any worker depends on it: create a scratch target, run a command through
    it, read the result back, press Escape, close it, and check it is gone. Returns (ok, lines).

    The command prints 6*7 worked out by the shell, so the marker shows only if the command ran, not merely
    because the typed text echoed."""
    lines = []
    ok, why = m.available()
    lines.append(f"{'OK' if ok else 'FAILED'} available: {why}")
    if not ok:
        return False, lines
    marker = f"cng-probe-{os.getpid()}-{int(time.time()) % 100000}"
    try:
        ref, tid = m.create(f"cng probe {marker[-5:]}", "cng-orchestrate multiplexer probe", str(cwd))
    except (MuxError, OSError) as e:
        return False, [*lines, f"FAILED create: {e}"]
    passed = True

    def step(name, good, detail=""):
        nonlocal passed
        passed = passed and good
        lines.append(f"{'OK' if good else 'FAILED'} {name}{': ' + detail if detail else ''}")
        return good

    try:
        if step("create", m.valid(tid), f"{ref} {tid}") and step("list", m.norm(tid) in m.list()):
            time.sleep(1)  # let the new shell reach its prompt
            m.send_line(tid, f"echo {marker}-$((6*7))")
            deadline, seen = time.time() + timeout, ""
            while time.time() < deadline:
                seen = m.read(tid, 20) or ""
                if f"{marker}-42" in seen:
                    break
                time.sleep(0.5)
            step("send and read", f"{marker}-42" in seen, "" if f"{marker}-42" in seen else f"last screen: {seen[-200:]!r}")
            m.key(tid, "Escape")
            step("key", True)
    except (MuxError, OSError) as e:
        step("send and read", False, str(e))
    finally:
        closed, err = m.close(tid)
        time.sleep(0.5)
        try:
            gone = m.norm(tid) not in m.list()
        except (MuxError, OSError) as e:
            gone, err = False, f"{err} {e}".strip()
        step("close", closed and gone, err if not (closed and gone) else "")
        try:
            m.cleanup()
        except (MuxError, OSError):
            pass
    return passed, lines
