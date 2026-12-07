"""What the orchestrator reads about the machine, on macOS and on Linux (WSL included).

The health check needs the process table and every process's working folder (a worktree is removed only when
no process sits inside it), a session switch the processes in a worktree that have its heavy-run lock file open,
and the tick's machine check needs the load and free memory. macOS answers with
`ps`, `lsof`, `sysctl` and `memory_pressure`; Linux with `ps` and `/proc`, so `lsof` needn't be installed.
Standard library only, like orch.py.
"""

from __future__ import annotations

import os
import platform
import re
import shutil
import subprocess

SYSTEM = platform.system()  # "Darwin" or "Linux"; tests set it to exercise the other branch
PROC = "/proc"


def is_mac():
    return SYSTEM == "Darwin"


def process_table():
    """Every process's command line, one per line."""
    cmd = ["ps", "-axo", "command"] if is_mac() else ["ps", "-eo", "args"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"{' '.join(cmd)} -> {r.returncode}: {r.stderr.strip()}")
    return r.stdout


def process_cwds():
    """(ok, paths): the working folders of running processes, and whether the scan can be trusted.

    On macOS a non-zero exit means lsof skipped something, so a partial list counts as a failed scan: the
    process it missed may be the one inside the worktree. On Linux, /proc gives each of the user's own
    processes. It hides the folder of another user's process, and of the user's own non-dumpable ones (ssh-agent,
    gpg-agent, a CI runner's); none of those is a session or a build that a worker started in its worktree, and
    every Linux machine has some, so counting them as a failed scan would keep every worktree forever."""
    if is_mac():
        r = subprocess.run(["lsof", "-d", "cwd", "-Fn"], capture_output=True, text=True)
        paths = [line[1:] for line in r.stdout.splitlines() if line.startswith("n")]
        return (r.returncode == 0 and bool(paths)), paths
    paths = []
    try:
        pids = [d for d in os.listdir(PROC) if d.isdigit()]
    except OSError:
        return False, []
    for pid in pids:
        try:
            paths.append(os.readlink(os.path.join(PROC, pid, "cwd")))
        except (FileNotFoundError, ProcessLookupError, PermissionError):
            continue  # exited during the scan, another user's, or one of the user's own that isn't dumpable
        except OSError:
            return False, paths
    return bool(paths), paths


def lock_users(lock_path, folder):
    """(checked, pids): the processes whose working folder is inside `folder` and that have `lock_path` open, so hold
    the lock or wait for it. Linux reads /proc/<pid>/fd; elsewhere `lsof` runs, when it is installed. `checked` is
    False when neither works, and then nobody can tell. A process that can't be read is skipped."""
    lock = os.path.realpath(os.path.expanduser(lock_path))
    root = os.path.realpath(os.path.expanduser(folder))

    def inside(cwd):
        try:
            return os.path.commonpath([os.path.realpath(cwd), root]) == root
        except ValueError:
            return False

    if not is_mac() and os.path.isdir(os.path.join(PROC, "self", "fd")):
        found = []
        for pid in (d for d in os.listdir(PROC) if d.isdigit()):
            base = os.path.join(PROC, pid)
            try:
                if not inside(os.readlink(os.path.join(base, "cwd"))):
                    continue
                fds = os.listdir(os.path.join(base, "fd"))
            except OSError:
                continue
            for fd in fds:
                try:
                    if os.path.realpath(os.readlink(os.path.join(base, "fd", fd))) == lock:
                        found.append(int(pid))
                        break
                except OSError:
                    continue
        return True, found
    if not shutil.which("lsof"):
        return False, []
    r = subprocess.run(["lsof", "-F", "p", "--", lock], capture_output=True, text=True)
    pids = [line[1:] for line in r.stdout.splitlines() if line.startswith("p") and line[1:].isdigit()]
    if not pids:
        return True, []  # lsof exits 1 and prints nothing when no process has the file open
    r = subprocess.run(["lsof", "-a", "-d", "cwd", "-F", "pn", "-p", ",".join(pids)], capture_output=True, text=True)
    found, pid = [], None
    for line in r.stdout.splitlines():
        if line.startswith("p"):
            pid = line[1:]
        elif line.startswith("n") and pid and pid.isdigit() and inside(line[1:]):
            found.append(int(pid))
    return True, found


def meminfo():
    """/proc/meminfo in kB, by field."""
    out = {}
    with open(os.path.join(PROC, "meminfo")) as f:
        for line in f:
            m = re.match(r"(\w+):\s+(\d+)", line)
            if m:
                out[m.group(1)] = int(m.group(2))
    return out


def load_and_free():
    """(15-minute load average, free memory in percent), or None when either can't be read."""
    try:
        if is_mac():
            load15 = float(_out(["sysctl", "-n", "vm.loadavg"]).strip(" {}\n").split()[2])
            free = int(re.search(r"free percentage:\s*(\d+)%", _out(["memory_pressure"])).group(1))
        else:
            with open(os.path.join(PROC, "loadavg")) as f:
                load15 = float(f.read().split()[2])
            mi = meminfo()
            free = int(100 * mi["MemAvailable"] / mi["MemTotal"])
    except (OSError, RuntimeError, AttributeError, IndexError, KeyError, ValueError, ZeroDivisionError):
        return None
    return load15, free


def total_memory_bytes():
    try:
        if is_mac():
            return int(_out(["sysctl", "-n", "hw.memsize"]).strip())
        return meminfo()["MemTotal"] * 1024
    except (OSError, RuntimeError, KeyError, ValueError):
        return None


def summary(path):
    """The lines `orch.py machine` prints for preflight step 7 and the tick's machine check."""
    lines = [f"system: {SYSTEM}{' (WSL)' if is_wsl() else ''}", f"cores: {os.cpu_count()}"]
    total = total_memory_bytes()
    lines.append(f"memory: {total / 2**30:.0f} GB" if total else "memory: unknown")
    lf = load_and_free()
    lines.append(f"load15: {lf[0]:.1f}  free memory: {lf[1]}%" if lf else "load15 and free memory: unknown")
    try:
        du = shutil.disk_usage(path)
        lines.append(f"disk free at {path}: {du.free / 2**30:.0f} GB of {du.total / 2**30:.0f} GB")
    except OSError as e:
        lines.append(f"disk free at {path}: unknown ({e})")
    return lines


def lock_cmd(path, seconds):
    """The command prefix that holds a lock file while a command runs: `lockf` on macOS, `flock` (util-linux) on
    Linux. Both wait up to `seconds` for the lock."""
    return f"lockf -k -t {seconds} {path}" if is_mac() else f"flock -w {seconds} {path}"


def is_wsl():
    if is_mac():
        return False
    try:
        with open(os.path.join(PROC, "version")) as f:
            return "microsoft" in f.read().lower()
    except OSError:
        return False


def _out(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"{' '.join(cmd)} -> {r.returncode}")
    return r.stdout
