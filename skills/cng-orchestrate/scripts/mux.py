"""Terminal multiplexer adapters for cng-orchestrate: cmux, tmux, herdr and Rex, and the contract a new one meets.

Every worker, Reviewer, Merger, review job and the tick loop runs in a target that the multiplexer owns: a cmux
workspace, a tmux window, a herdr workspace, a tab in the run's Rex session. `orch.py` needs nine things from it,
the methods of `Mux` below.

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
import json
import os
import pathlib
import re
import shutil
import subprocess
import time
import types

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
    run_dir = None  # the run folder, for an adapter that keeps state there; None outside a run (`mux check`)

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

    def wake_id(self):
        """The pane the tick loop wakes: the orchestrator's own, unless the adapter can't be sure which that is."""
        return self.self_id()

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

    def reachable(self, target):
        """Whether `target` lives where this adapter's calls go. tmux overrides it: its ids are per server."""
        return self.valid(target)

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

    def resolve(self, target):
        """(id, None) for the target a screen read of `target` means, or (None, why). An id stands for itself. A
        workspace, the `ref` that `list` gives a target (a herdr workspace, a tmux window, a Rex tab, a cmux
        `workspace:<n>`), stands for its one pane; one that holds several is refused with their ids, because a
        screen read must name one."""
        if self.valid(target):
            return self.norm(target), None
        try:
            panes = sorted(t for t, w in self.list().items() if w.get("ref") == target)
        except Exception as e:  # noqa: BLE001  an adapter the orchestrator wrote may raise anything
            return None, f"couldn't list {self.name}'s targets: {e}"
        if len(panes) == 1:
            return panes[0], None
        if panes:
            return None, f"{target} holds {len(panes)} panes in {self.name}; read one of them: {', '.join(panes)}"
        return None, f"{target!r} is no {self.name} target or workspace (see `mux list`)"

    def read(self, target, lines=6):
        """The screen's last lines, or None when it can't be read (the health check tells the two apart).
        Reading the orchestrator's own pane is fine."""
        if not self.valid(target):
            return None
        try:
            return self.capture(self.norm(target), int(lines))
        except Exception:  # noqa: BLE001  an adapter the orchestrator wrote may raise anything; unreadable is None
            return None

    def close(self, target):
        if not self.valid(target):
            return False, f"not a {self.name} target: {target!r}"
        me = self.self_id()
        if me and self.norm(target) == self.norm(me):
            return False, "refusing to close the orchestrator's own workspace"
        return self.close_target(self.norm(target))

    def status(self, target, text):
        if not self.valid(target):
            return
        try:
            self.label(self.norm(target), text[:80])
        except Exception:  # noqa: BLE001, S110  cosmetic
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
    otherwise, with one window per target. It works detached, so in schedule mode the orchestrator needn't run
    inside tmux. Watch with `tmux attach -t cng-<epic>`.

    tmux numbers panes from %0 again on every new server (a reboot, `kill-server`, or the last session
    ending), so a bare `%12` stored before a restart could name someone else's pane. An id here is the pane
    and its server's pid, `%12@4242`, and every call checks that server is the one running now.

    tmux expands formats, `#(shell command)` included, in window names, start folders and session names. Names
    come from issue titles, so every `#` in a name or folder is doubled, and session names are checked."""

    name = "tmux"
    binary = "tmux"
    id_re = re.compile(r"%\d+@\d+")
    HOME_WINDOW = "cng-home"
    SESSION_RE = re.compile(r"[A-Za-z0-9_-]{1,64}")

    @staticmethod
    def literal(text):
        """Text that tmux keeps as it is where it would expand formats."""
        return str(text).replace("#", "##")

    def session(self):
        sess = str(self.cfg.get("tmux_session") or f"cng-{self.cfg.get('epic', 'run')}")
        if not self.SESSION_RE.fullmatch(sess):
            raise MuxError(f"tmux_session {sess!r} may use only letters, digits, - and _ (tmux expands the rest)")
        return sess

    def cli(self, *args, check=True, input=None):
        sock = self.cfg.get("tmux_socket")
        return self.run(["tmux", *(["-L", str(sock)] if sock else []), *args], check=check, input=input)

    def server_pid(self):
        r = self.cli("display-message", "-p", "#{pid}", check=False)
        pid = (r.stdout or "").strip()
        return pid if r.returncode == 0 and pid.isdigit() else None

    def pane(self, target):
        """The bare pane id, once the id's server is the one running now."""
        pane, _, pid = target.partition("@")
        if not pid or pid != self.server_pid():
            raise MuxError(f"{target} belongs to a tmux server that isn't the one running now")
        return pane

    def reachable(self, target):
        try:
            self.pane(self.norm(target))
            return True
        except MuxError:
            return False

    def self_id(self):
        """The orchestrator's pane, qualified by the pid of the server it runs on ($TMUX is `socket,pid,index`)."""
        pane, parts = os.environ.get("TMUX_PANE"), os.environ.get("TMUX", "").split(",")
        return f"{pane}@{parts[1]}" if pane and len(parts) >= 2 and parts[1].isdigit() else None

    def available(self):
        if not shutil.which("tmux"):
            return False, "tmux is not installed"
        r = self.cli("-V", check=False)
        m = re.search(r"(\d+)\.(\d+)", r.stdout or "")
        if not m or (int(m.group(1)), int(m.group(2))) < (3, 1):
            return False, f"tmux 3.1 or later is needed for pane options; found {(r.stdout or '').strip() or 'unknown'}"
        try:
            self.session()
        except MuxError as e:
            return False, str(e)
        return True, (r.stdout or "").strip()

    @staticmethod
    def no_server(err):
        """Whether tmux failed only because no server runs: then no target is alive. Any other failure to
        connect (permission denied, too many files) says nothing about the targets, so it raises."""
        err = err.lower()
        return "no server running" in err or ("error connecting" in err and (
            "no such file or directory" in err or "connection refused" in err))

    def ensure_session(self):
        """Create the run's session on first use, with a home window, started in the home folder so it holds no
        worktree, that keeps the session alive when every worker's window has closed."""
        if self.cli("has-session", "-t", f"={self.session()}", check=False).returncode != 0:
            self.cli("new-session", "-d", "-s", self.session(), "-n", self.HOME_WINDOW,
                     "-c", self.literal(os.path.expanduser("~")))

    def list(self):
        """Every pane of the run's session. `list-panes -a`, filtered here, because `-s -t` on a server without
        the run's session fails ("can't find window"), which would read as an error, not as no targets."""
        r = self.cli("list-panes", "-a", "-F",
                     "#{session_name}\t#{pane_id}@#{pid}\t#{session_name}:#{window_index}\t#{window_name}", check=False)
        if r.returncode != 0:
            err = (r.stderr or r.stdout or "").strip()
            if self.no_server(err):
                return {}
            raise MuxError(f"tmux list-panes -> {r.returncode}: {err[:160]}")
        found, sess = {}, self.session()
        for line in r.stdout.splitlines():
            parts = line.split("\t", 3)
            if len(parts) == 4 and parts[0] == sess and self.id_re.fullmatch(parts[1]):
                found[parts[1]] = {"ref": parts[2], "name": parts[3]}
        return found

    def create(self, name, description, cwd):
        self.ensure_session()
        out = self.cli("new-window", "-d", "-P", "-F", "#{pane_id}@#{pid}\t#{session_name}:#{window_index}",
                       "-t", f"={self.session()}:", "-n", self.literal(name), "-c", self.literal(cwd)).stdout.strip()
        parts = out.split("\t")
        if len(parts) != 2 or not self.id_re.fullmatch(parts[0]):
            raise MuxError(f"could not read the new window from: {out!r}")
        self.cli("set-option", "-p", "-t", parts[0].partition("@")[0], "@cng_description", description, check=False)
        return parts[1], parts[0]

    def cleanup(self):
        """End the run's session when only its home window is left: the next create starts it again."""
        if set(w["name"] for w in self.list().values()) <= {self.HOME_WINDOW}:
            self.cli("kill-session", "-t", f"={self.session()}", check=False)

    def close_target(self, target):
        try:
            pane = self.pane(target)
        except MuxError as e:
            return False, str(e)
        r = self.cli("kill-window", "-t", pane, check=False)
        return r.returncode == 0, (r.stderr or r.stdout or "").strip()

    def paste(self, target, text):
        """Through a named buffer, from stdin, so nothing in the text is read as a tmux key name; `-p` pastes
        it bracketed when the program asked for that, and `-d` deletes the buffer. The name is unique per call:
        the tick and the loop can paste at the same moment."""
        pane = self.pane(target)
        buf = f"cng-{os.getpid()}-{time.time_ns()}"
        self.cli("load-buffer", "-b", buf, "-", input=text)
        self.cli("paste-buffer", "-p", "-d", "-b", buf, "-t", pane)

    def press(self, target, key, check=True):
        self.cli("send-keys", "-t", self.pane(target), key, check=check)

    def capture(self, target, lines):
        r = self.cli("capture-pane", "-p", "-J", "-t", self.pane(target), "-S", f"-{lines}", check=False)
        return last_lines(r.stdout, lines) if r.returncode == 0 else None

    def label(self, target, text):
        self.cli("set-option", "-p", "-t", self.pane(target), "@cng_status", text, check=False)


class Herdr(Mux):
    """herdr, the multiplexer for coding agents, on macOS or Linux. Each target is a herdr workspace, addressed
    by its root pane (`w3:p1`, or `wA:p1` after `w9`); herdr never reuses those ids. `herdr_session` names a
    session other than the default, for an orchestrator that runs outside herdr. Its server must be running:
    start herdr, or `herdr server` for a headless one."""

    name = "herdr"
    binary = "herdr"
    id_re = re.compile(r"w[0-9A-Za-z]+:p[0-9A-Za-z]+")  # past w9 herdr counts on in letters: wA, wB, ...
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


class Rex(Mux):
    """Rex, the terminal and multiplexer, on macOS or Linux. The run gets its own Rex session, `cng-<epic>` unless
    `rex_session` says otherwise, with one tab per target, so the whole run sits together in Rex's session picker.
    A target is a terminal block, by its full id (`block:<uuid>`). Rex never reuses an id and keeps it when its tab
    moves to another session, so `list` reads every session.

    Every call names the block's session by the block itself (`--session <block> --block <block>`): without
    --session Rex looks a block up only in the caller's own session, and with no --block it types into the caller's
    own pane. Every call also passes `--autostart=false`, so a stopped server never becomes a new, empty one that
    lists no targets. Rex keeps labels as plain text; only a leading `-`, which its CLI would read as an option, is
    dropped from names."""

    name = "rex"
    binary = "rex"
    id_re = re.compile(r"block:[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
    SESSION_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}")
    NESTED = ("TMUX", "STY", "ZELLIJ")  # tmux, GNU screen, zellij
    STATE = "rex-session.json"  # in the run folder: the run's session, by id
    TAIL_BYTES = 64 * 1024
    BLOB_MAX = 960 * 1024  # the most one blob_read returns

    def cli(self, *args, check=True, input=None):
        return self.run(["rex", "--autostart=false", *args], check=check, input=input)

    def ask(self, *args):
        out = self.cli(*args).stdout
        try:
            return json.loads(out or "{}") or {}
        except ValueError as e:
            raise MuxError(f"rex {' '.join(args[:3])} gave no JSON: {out.strip()[:160]}") from e

    def on(self, target):
        return f"--session={target}", f"--block={target}"

    def call(self, target, method, args=None):
        return self.ask("block", "call", *self.on(target), method, *([json.dumps(args)] if args else []))

    @staticmethod
    def plain(text):
        return CONTROL_CHARS.sub(" ", str(text)).lstrip("- ").strip() or "cng"

    def session_label(self):
        label = str(self.cfg.get("rex_session") or f"cng-{self.cfg.get('epic', 'run')}")
        if not self.SESSION_RE.fullmatch(label):
            raise MuxError(f"rex_session {label!r} may use only letters, digits, ., - and _, and starts with a letter or digit")
        return label

    def sessions(self):
        return [s for s in self.ask("ls", "--json").get("sessions") or [] if s.get("session_id")]

    def remembered(self):
        """The run's session id as the run folder last saw it, or None."""
        try:
            return json.loads((self.run_dir / self.STATE).read_text()).get("session_id") if self.run_dir else None
        except (OSError, ValueError, AttributeError):
            return None

    def remember(self, sid):
        if self.run_dir and sid:
            (self.run_dir / self.STATE).write_text(json.dumps({"session_id": sid, "label": self.session_label()}) + "\n")

    def run_session(self):
        """The run's session id, or None. An agent can rename the session its pane is in, and Rex's own Claude Code
        hook tells every new session to, so the run folder remembers the session by id; without that, the oldest
        session with the run's label (Rex ids sort by creation time). A renamed session gets its label back."""
        label = self.session_label()
        labels = {s["session_id"]: s.get("label") for s in self.sessions()}
        sid = self.remembered()
        if sid not in labels:
            named = sorted(i for i, lb in labels.items() if lb == label)
            sid = named[0] if named else None
            self.remember(sid)
        if sid and labels[sid] != label:
            self.cli("session", "rename", sid, label, check=False)
        return sid

    def self_id(self):
        """The orchestrator's pane, from $REX_BLOCK, which Rex sets in each terminal it opens. Never typed into or
        closed, even when it hosts a tmux, screen, zellij or herdr that the orchestrator runs inside."""
        me = os.environ.get("REX_BLOCK", "")
        return me if self.id_re.fullmatch(me) else None

    def wake_id(self):
        """None inside a tmux, screen, zellij or herdr started in a Rex pane: they hand $REX_BLOCK down to their own
        panes, where it names the pane hosting them, not the orchestrator's, so the loop refuses to start."""
        if any(os.environ.get(v) for v in self.NESTED) or os.environ.get("HERDR_ENV") == "1":
            return None
        return self.self_id()

    def available(self):
        if not shutil.which("rex"):
            return False, "rex is not installed"
        r = self.cli("whoami", "--json", check=False)
        try:
            version = (json.loads(r.stdout or "{}") or {}).get("rex_version")
        except ValueError:
            version = None
        if r.returncode != 0 or not version:
            return False, f"Rex's server didn't answer ({(r.stderr or r.stdout).strip()[:160]}); open Rex, or start `rex server`"
        try:
            self.session_label()
        except MuxError as e:
            return False, str(e)
        return True, f"Rex {version} answers"

    def reachable(self, target):
        return self.valid(target) and self.cli("block", "inspect", f"--session={target}", target, "--json",
                                               check=False).returncode == 0

    def in_session(self, sid, *args):
        """A session command's JSON, or None when the session ended after `rex ls` named it."""
        r = self.cli(*args, check=False)
        err = (r.stderr or r.stdout or "").strip()
        if r.returncode != 0 and f'session target "{sid}" not found' in err:
            return None
        if r.returncode != 0:
            raise MuxError(f"rex {' '.join(args[:2])} -> {r.returncode}: {err[:160]}")
        try:
            return json.loads(r.stdout or "{}") or {}
        except ValueError as e:
            raise MuxError(f"rex {' '.join(args[:2])} gave no JSON: {err[:160]}") from e

    def scan(self):
        """{block id: (session id, window id)} for every block, read one session at a time."""
        found = {}
        for s in self.sessions():
            sid = s["session_id"]
            for b in (self.in_session(sid, "block", "ls", f"--session={sid}", "--json") or {}).get("blocks") or []:
                if self.id_re.fullmatch(b.get("block_id") or ""):
                    found[b["block_id"]] = (sid, b.get("window_id"))
        return found

    def list(self):
        """Every block of every session. Rex lists blocks one session at a time, so a tab moved from a session not
        yet read to one already read is in neither; a second scan finds it, and a block in either counts as live.
        At worst a tab closed in between looks alive until the next call. `session inspect` names the tabs."""
        first = self.scan()
        blocks = {**first, **self.scan()}
        names = {}
        for sid in {sid for sid, _ in blocks.values()}:
            data = self.in_session(sid, "session", "inspect", sid, "--json") or {}
            names.update({w.get("window_id"): w.get("label") or "" for w in data.get("windows") or []})
        return {bid: {"ref": wid or sid, "name": names.get(wid, "")} for bid, (sid, wid) in blocks.items()}

    def create(self, name, description, cwd):
        """A tab in the run's session, which the first target creates. `rex new` shows the session in no app, and
        `--focus=false` keeps the tab the user is reading in front."""
        label, sid = self.plain(name), self.run_session()
        if sid:
            out = self.ask("window", "new", f"--session={sid}", f"--cwd={cwd}", "--focus=false", "--json", label)
        else:
            made = self.ask("new", f"--cwd={cwd}", f"--window={label}", "--json", self.session_label())
            self.remember(made.get("session_id"))
            out = (made.get("initial_windows") or [{}])[0]
        blocks = out.get("block_ids") or []
        if not blocks or not self.id_re.fullmatch(blocks[0]):
            raise MuxError(f"could not read the new tab from: {out!r}")
        return out.get("window_id") or blocks[0], blocks[0]

    def close_target(self, target):
        r = self.cli("block", "close", f"--session={target}", target, check=False)
        return r.returncode == 0, (r.stderr or r.stdout or "").strip()

    def cleanup(self):
        """End the run's session once no tab is left in it. Rex sometimes keeps an empty session, so the run's last
        step calls this (`orch.py mux cleanup`). A session that still holds a tab is left alone."""
        sid = self.run_session()
        listed = self.in_session(sid, "block", "ls", f"--session={sid}", "--json") if sid else None
        if listed is not None and not listed.get("blocks"):
            self.cli("kill", sid, check=False)

    def bracketed(self, target):
        modes = self.call(target, "modes").get("modes") or []
        return any(m.get("number") == 2004 and not m.get("ansi") and m.get("set") for m in modes)

    def paste(self, target, text):
        """From stdin, so no text reads as an option. `rex send` types bytes as they are, so when the program turned
        on bracketed paste (mode 2004) the text goes between its markers, as a terminal pastes. Control characters
        are stripped before this, so the text can't end the paste early."""
        if self.bracketed(target):
            text = f"\x1b[200~{text}\x1b[201~"
        self.cli("send", *self.on(target), input=text)

    def press(self, target, key, check=True):
        self.cli("send-key", *self.on(target), {"Enter": "enter", "Escape": "escape"}[key], check=check)

    def capture(self, target, lines):
        """The screen's last lines. A terminal keeps up to 64 MiB of scrollback, so only the end is read: `format`
        with max_bytes returns the start and the length, then `blob_read` the last TAIL_BYTES of the same result.
        A tail that starts past the beginning may start inside a line, or a character, so its first line is dropped."""
        first = self.call(target, "format", {"format": "text", "unwrap": True, "max_bytes": self.TAIL_BYTES})
        text = first.get("content") or ""
        if first.get("id") is not None:
            offset = max(0, int(first.get("total") or 0) - self.TAIL_BYTES)
            tail = self.call(target, "blob_read", {"id": first["id"], "offset": offset, "max_bytes": self.BLOB_MAX})
            if not tail.get("eof"):
                raise MuxError("rex blob_read didn't reach the end of the screen")
            text = tail.get("data") or ""
            if offset:
                text = text.split("\n", 1)[-1]
        return last_lines(text, lines)

    def label(self, target, text):
        """The phase on the tab's pane, on every tick; and the run's session gets its label back, if a session
        started since renamed it."""
        self.cli("block", "rename", f"--session={target}", target, self.plain(text), check=False)
        self.run_session()


ADAPTERS = {"cmux": Cmux, "tmux": Tmux, "herdr": Herdr, "rex": Rex}


def detect(env=None, which=shutil.which):
    """(name, why): the multiplexer a new run should use when its config names none. The one the orchestrator
    runs inside wins, innermost first; then the first one installed."""
    env = os.environ if env is None else env
    if env.get("HERDR_ENV") == "1" and env.get("TMUX"):
        # Panes of a tmux started inside herdr inherit herdr's variables, and the other way round: which one
        # is inside can't be told, and the wrong one would wake the wrong pane.
        return None, "the orchestrator runs inside both herdr and tmux; name the one to use with `multiplexer`"
    if env.get("HERDR_ENV") == "1":
        return "herdr", "the orchestrator runs inside herdr"
    if env.get("TMUX"):
        return "tmux", "the orchestrator runs inside tmux"
    # After herdr and tmux: Rex is also the terminal app they run in, and hands its $REX_BLOCK down to their panes.
    if env.get("REX_BLOCK"):
        return "rex", "the orchestrator runs inside Rex"
    if env.get("CMUX_WORKSPACE_ID"):
        return "cmux", "the orchestrator runs inside cmux"
    for name in ("tmux", "herdr", "rex", "cmux"):
        if which(name):
            return name, f"{name} is installed"
    return None, "no supported multiplexer found: install tmux, herdr, Rex, or cmux on macOS"


def sha256(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def in_run(m, run_dir):
    m.run_dir = pathlib.Path(run_dir).resolve() if run_dir else None
    return m


def load(spec, run=default_run, cfg=None, run_dir=None, approved_only=True):
    """The adapter `spec` names: a bundled name, or a file in the run folder that defines `Adapter(Mux)`.

    A file must sit inside the run folder, and unless `approved_only` is off (the probe, before the user is
    asked), its SHA-256 must equal the config's `multiplexer_sha256`, so an adapter that changed after the user
    approved it doesn't load."""
    cfg = cfg or {}
    if spec in ADAPTERS:
        return in_run(ADAPTERS[spec](run=run, cfg=cfg), run_dir)
    if not run_dir:
        raise MuxError(f"unknown multiplexer {spec!r}: name one of {', '.join(ADAPTERS)}, or an adapter file in the run folder")
    root = pathlib.Path(run_dir).resolve()
    path = pathlib.Path(spec).expanduser()
    path = (path if path.is_absolute() else root / path).resolve()
    if root not in path.parents or not path.is_file():
        raise MuxError(f"MUX_NOT_FOUND: an adapter file must exist inside the run folder {root}; got {spec!r}")
    data = path.read_bytes()  # hashed and run from the same bytes: the file can't change in between
    digest = hashlib.sha256(data).hexdigest()
    if approved_only and cfg.get("multiplexer_sha256") != digest:
        raise MuxError(f"MUX_NOT_APPROVED: {path.name} (sha256 {digest}) isn't the adapter the user approved. Ask the "
                       "user (references/preflight.md step 10) and wait; don't set multiplexer_sha256 yourself.")
    mod = types.ModuleType(f"cng_mux_{digest[:12]}")
    mod.__file__ = str(path)
    exec(compile(data, str(path), "exec"), mod.__dict__)  # no import machinery, so no cached .pyc in its place
    cls = getattr(mod, "Adapter", None)
    if not (isinstance(cls, type) and issubclass(cls, Mux)):
        raise MuxError(f"{path.name} defines no `class Adapter(Mux)`")
    return in_run(cls(run=run, cfg=cfg), run_dir)


def probe(m, cwd, timeout=20):
    """Prove an adapter works before any worker depends on it: create a scratch target, run a command through
    it and read the result back, press Escape, close it, and check it is gone. Returns (ok, lines).

    The command prints 6*7 worked out by the shell, so the marker shows only if the command ran, not merely
    because the typed text echoed. Any exception, from a bundled adapter or one the orchestrator wrote, is a
    FAILED line, never a traceback."""
    lines = []
    try:
        ok, why = m.available()
    except Exception as e:  # noqa: BLE001  a probe reports every failure
        ok, why = False, f"{type(e).__name__}: {e}"
    lines.append(f"{'OK' if ok else 'FAILED'} available: {why}")
    if not ok:
        return False, lines
    marker = f"cng-probe-{os.getpid()}-{int(time.time()) % 100000}"
    try:
        ref, tid = m.create(f"cng probe {marker[-5:]}", "cng-orchestrate multiplexer probe", str(cwd))
    except Exception as e:  # noqa: BLE001
        return False, [*lines, f"FAILED create: {type(e).__name__}: {e}"]
    passed = True

    def step(name, good, detail=""):
        nonlocal passed
        passed = passed and good
        lines.append(f"{'OK' if good else 'FAILED'} {name}{': ' + detail if detail else ''}")
        return good

    def ran(command, seen_marker):
        m.send_line(tid, command)
        deadline, seen = time.time() + timeout, ""
        while time.time() < deadline:
            seen = m.read(tid, 20) or ""
            if seen_marker in seen:
                return True, ""
            time.sleep(0.5)
        return False, f"last screen: {seen[-200:]!r}"

    try:
        if step("create", m.valid(tid), f"{ref} {tid}") and step("list", m.norm(tid) in m.list()):
            time.sleep(1)  # let the new shell reach its prompt
            step("send and read", *ran(f"echo {marker}-$((6*7))", f"{marker}-42"))
            m.key(tid, "Escape")
            step("key", True)
    except Exception as e:  # noqa: BLE001
        step("send and read", False, f"{type(e).__name__}: {e}")
    finally:
        try:
            closed, err = m.close(tid)
            time.sleep(0.5)
            gone = m.norm(tid) not in m.list()
        except Exception as e:  # noqa: BLE001
            closed, gone, err = False, False, f"{type(e).__name__}: {e}"
        step("close", closed and gone, err if not (closed and gone) else "")
        try:
            m.cleanup()
        except Exception:  # noqa: BLE001, S110  tidying only
            pass
    return passed, lines
