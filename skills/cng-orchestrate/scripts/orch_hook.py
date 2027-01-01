#!/usr/bin/env python3
"""Hook for sessions that the cng-orchestrate skill's scripts/orch.py launched.

Claude Code and Copilot CLI both run the hooks in a checkout's git-ignored `.claude/settings.local.json`,
written under Claude Code's event names, and feed each one a JSON object on standard input. Codex CLI runs the same
entries from its command line, with the same names and fields. orch.py writes
the entries there (`install_hooks`), never in the committed settings, and each one first checks `ORCH_HOOK`,
which only orch.py's launch commands set, so a session nobody orchestrates runs a shell test and nothing else.

    python3 orch_hook.py <event>     event: session-start, prompt, stop, notification, pre-bash, post-bash

It reads `ORCH_RUN_DIR` (the run folder), `ORCH_TARGET` (an item number, a Jira key, or a role slot),
`ORCH_BRIEF` (the brief the session works from) and, under Codex, `ORCH_SESSION` (the run's own id for the session,
which every event then carries; `session-start` adds the id Codex chose to `<run>/threads/<ORCH_SESSION>`), and appends one JSON line to `<run>/events/<target>.ndjson`:
the time, the event, the session id, and a few fields named below. It records no prompt, no tool input, and no
tool output, except the number of a PR that `gh pr create`, or with `forge: bitbucket` a command that creates a
PR, printed. orch.py reads these lines to tell when a session went idle, started, or opened a PR, instead of
reading its screen.

`session-start` after a compaction or a resume prints Claude Code's `additionalContext`, so the session
knows where its brief is without re-reading it. `pre-bash` catches the ordinary ways to do what a run forbids; it is
no sandbox, and a session set on getting round it can, through a script for one. It refuses the few commands no orchestrated session
may run, another agent session, a cleared environment (`env -i`), any orch.py subcommand the session's brief doesn't name, and the
programs of `notify.command` and `notify.replies_command`, which reach the user; with
`forge: bitbucket` in the run's config.json, also a direct Bitbucket merge, queue or delete call,
the repository's own queue commands (`bitbucket.merge_commands`), any read of the Git credential, any mention
of the run's session variables, and `bb-review` or `bb-resolve` from a session that isn't a Reviewer slot holding
a running job. Any error lets the session carry on: a hook must never stop the work it observes.
"""

import contextlib
import json
import os
import re
import shlex
import sys
import time

EVENTS = ("session-start", "prompt", "stop", "notification", "pre-bash", "post-bash")
# Item numbers and role slots only, so the target can't name a path outside the events folder.
TARGET_RE = re.compile(r"^[A-Za-z0-9_-]{1,40}$")
MAX_LINE = 2048
PR_URL = re.compile(r"https://github\.com/([\w.-]+/[\w.-]+)/pull/(\d+)")
BB_PR_URL = re.compile(r"https://bitbucket\.org/([\w.-]+/[\w.-]+)/pull-requests/(\d+)")
# A worker's own target: an issue number or a Jira key.
ITEM_TARGET = re.compile(r"^(?:\d+|[A-Z][A-Z0-9_]*-[1-9][0-9]*)$")
REBASE_HELP = "Rebase instead: `git fetch origin && git rebase origin/main`, then `git push --force-with-lease`."
MERGE_MAIN = "Never merge main into a branch. " + REBASE_HELP
NO_MERGE = "Only the Merger or the orchestrator merges a PR in this run. Leave it open and say in your status that it's ready."
NO_UPDATE = "No process updates a PR branch from main; the branch's author rebases it. " + REBASE_HELP
NO_COPILOT = "Request no Copilot (AI) review: the run's Reviewer sessions review every PR."
NO_REVIEW_EDIT = ("Only a review job edits, deletes or dismisses a review or a review comment, or resolves a review "
                  "thread: the merge reads them as the reviewers and people wrote them. Reply on the thread or post a "
                  "new comment instead.")
NO_BB_MERGE = ("Only the orchestrator's merge step adds a PR to Bitbucket's merge queue or takes one out; a direct "
               "merge call merges at once when the queue isn't active. Leave the PR open and say in your status that "
               "it's ready.")
NO_CREDENTIAL = ("No session reads the Git credential: orch.py's Bitbucket commands (`bb-ci`, `bb-reply`) use it for "
                 "you, and the repository's own tools read it themselves.")
NO_REVIEW_POST = ("Only a review job's own session posts a review or resolves a comment (`bb-review`, `bb-resolve`). "
                  "Reply on your PR with `bb-reply`, and leave findings to the next review job.")
NO_SESSION_VARS = ("No session sets, clears or reads the run's session variables (ORCH_TARGET, ORCH_RUN_DIR, ORCH_HOOK, "
                   "ORCH_BRIEF, ORCH_SESSION): orch.py and this hook decide who a session is from them.")
NO_NOTIFY = ("Only the orchestrator messages the user and reads the user's replies (`notify.command`, "
             "`notify.replies_command`). Say what the user should know in your status note or a question file.")
# A session a worker starts itself can run outside the run's hooks: Codex gets them on its command line only.
AGENT_PROGRAMS = frozenset({"claude", "codex", "copilot"})
AGENT_PACKAGES = ("@anthropic-ai/claude-code", "@openai/codex", "@github/copilot")
PACKAGE_RUNNERS = {"npx": None, "bunx": None, "npm": ("exec", "x"), "pnpm": ("exec", "dlx"), "yarn": ("dlx",), "bun": ("x",)}
NO_AGENT = ("No session starts another agent session (`claude`, `codex`, `copilot`): it would run outside this run's rules. "
            "Use your own sub-agents. `--version` and `--help` are fine.")
NO_ENV_CLEAR = ("No session clears its environment (`env -i`, `env -`, `env --ignore-environment`): orch.py and this "
                "hook tell sessions apart by it. Set or unset the one variable you need instead.")
REVIEW_SLOTS = ("reviewer", "reviewer2", "reviewer3")
REVIEW_COMMANDS = {"bb-review", "bb-resolve"}
# The orch.py commands each session's brief names. orch.py refuses every other command for a session the run started
# (`REFUSED`), and this hook refuses them by subcommand. A long-lived GitHub Reviewer or Merger, and a GitHub review
# job, name none.
WORKER_COMMANDS = frozenset({"decide"})
BB_WORKER_COMMANDS = frozenset({"decide", "bb-reply", "bb-ci"})
BB_REVIEW_JOB_COMMANDS = BB_WORKER_COMMANDS | {"bb-review", "bb-resolve"}
# The Manager's own: it reads what waits, re-delivers in fixed words, and keeps the owner's questions.
MANAGER_COMMANDS = frozenset({"manager-check", "manager-tell", "owner-questions", "owner-answer"})
NO_MANAGER_SHELL = ("The Manager runs only its own command, `<run folder>/bin/manager`, one call at a time. Anything "
                    "else isn't its to run: say in your check's last line what you needed.")
PYTHON = re.compile(r"^python(?:3(?:\.\d+)?)?$")
PYTHON_VALUE_OPTIONS = {"-W", "-X", "--check-hash-based-pycs"}
ENV_VALUE_OPTIONS = {"-u", "-C", "-S", "--unset", "--chdir", "--split-string"}
REVIEW_COMMAND_TEXT = re.compile(r"\bbb-(?:review|resolve)\b")
SESSION_VARS = re.compile(r"\bORCH_(?:TARGET|RUN_DIR|HOOK|BRIEF|SESSION)\b")
UUID = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}")
BB_RISKY_API = re.compile(r"/merge\b|merge-queues|\bDELETE\b", re.I)
CREDENTIAL_FILES = re.compile(r"\.git-credentials|\bgit/credentials\b")
GIT_CREDENTIAL_TEXT = re.compile(r"\bgit\b[\s\S]*?\bcredential\s+(?:fill|get)\b|\bgit[ -]credential-[\w-]+\s+get\b")

# Words that run the command after them: `env FOO=1 git ...`, `command git ...`, `nice -n 5 git ...`, and the
# shell's own keywords, so `if ...; then git merge main; fi` reads `git merge main`.
WRAPPERS = {"env", "command", "exec", "time", "nohup", "nice", "timeout", "builtin", "noglob", "xargs", "sudo",
            "if", "then", "elif", "else", "do", "while", "until", "!"}
SHELLS = {"bash", "sh", "zsh", "dash"}
SCRIPT_RUNNERS = SHELLS | {"source", ".", "python", "python3", "perl", "node"}
ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
OPERATORS = ";&|(){}!\n"
# git's options that come before the subcommand and take a value.
GIT_VALUE_OPTIONS = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path", "--super-prefix", "--config-env"}
MAIN_REF = re.compile(r"^(?:[\w.-]+/)?main$|^FETCH_HEAD$|^refs/(?:heads|remotes/[\w.-]+)/main$")
GH_VALUE_OPTIONS = {"-R", "--repo", "--hostname"}
MERGE_API = re.compile(r"pulls/\d+/merge\b|\b(?:mergePullRequest|enablePullRequestAutoMerge)\b")
UPDATE_API = re.compile(r"pulls/\d+/update-branch\b|\bupdatePullRequestBranch\b")
# Every session signs in as the same account, so a worker could edit a reviewer's comment to read "fixed". REST paths
# count only with a method that writes; the GraphQL mutations by name.
REVIEW_EDIT_PATH = re.compile(r"(?:^|/)(?:pulls/comments/\d+|issues/comments/\d+|pulls/\d+/reviews/\d+(?:/dismissals)?)/?(?:$|\?)")
REVIEW_EDIT_MUTATION = re.compile(
    r"\b(?:updatePullRequestReview(?:Comment)?|deletePullRequestReview(?:Comment)?|dismissPullRequestReview|"
    r"updateIssueComment|deleteIssueComment|resolveReviewThread|unresolveReviewThread|minimizeComment)\b")
# Unreadable shell (an unclosed quote) is checked as plain text, across lines.
RAW = (
    (re.compile(r"\bgh\b[\s\S]*?\bpr\s+merge\b|\bgh\b[\s\S]*?(?:pulls/\d+/merge\b|mergePullRequest|enablePullRequestAutoMerge)"), NO_MERGE),
    (re.compile(r"\bgh\b[\s\S]*?(?:\bpr\s+update-branch\b|pulls/\d+/update-branch\b|updatePullRequestBranch)"), NO_UPDATE),
    (re.compile(r"\bgit\b[\s\S]*?\bmerge\s+(?:\S+\s+)*(?:[\w.-]+/)?main\b"), MERGE_MAIN),
    (re.compile(r"\benv(?:\s+-\S*|\s+[A-Za-z_]\w*=\S*)*\s+(?:-\w*i\w*|-|--ignore-environment)(?=\s|$)"), NO_ENV_CLEAR),
    (re.compile(r"\bgh\b[\s\S]*?" + REVIEW_EDIT_MUTATION.pattern), NO_REVIEW_EDIT),
)


def stamp():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def words_of(command):
    """The command's simple commands as lists of words, split at `;`, `&&`, `|`, newlines and the like, or None
    when the shell syntax can't be read (an unclosed quote). A backslash before a newline joins the lines."""
    lexer = shlex.shlex(re.sub(r"\\\r?\n", " ", command), posix=True, punctuation_chars=OPERATORS)
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = ""
    try:
        tokens = list(lexer)
    except ValueError:
        return None
    parts, cur = [], []
    for t in tokens:
        if set(t) <= set(OPERATORS):
            if cur:
                parts.append(cur)
            cur = []
        else:
            cur.append(t)
    if cur:
        parts.append(cur)
    return parts


def expand_env(words):
    """The words with each `env -S 'git merge main'` string split in place, as `env` itself reads it: its words are more
    options, assignments and the command, so every check after this sees the command that runs."""
    for at, w in enumerate(words):
        if os.path.basename(w) != "env":
            continue
        rest, options = list(words[at + 1:]), []
        while rest and (rest[0].startswith("-") or ASSIGNMENT.match(rest[0])):
            o = rest.pop(0)
            split = re.fullmatch(r"(?:-([0iv]*)S|--split-string=?)([\s\S]*)", o)
            if split:
                text = (split.group(2) or (rest.pop(0) if rest else "")).replace("\\_", " ")  # env's own escape for a space
                options += [f"-{split.group(1)}"] if split.group(1) else []
                try:
                    rest = shlex.split(text) + rest
                except ValueError:
                    rest = text.split() + rest
                continue
            options.append(o)
            if o in ENV_VALUE_OPTIONS and rest:
                options.append(rest.pop(0))
        return [*words[:at + 1], *options, *expand_env(rest)]
    return words


def looks_up(args):
    """Whether `command` with these arguments only looks a program up (`command -v codex`, `command -p -V codex`)."""
    flags = []
    for a in args:
        if not re.fullmatch(r"-[pvV]+", a):
            break
        flags.append(a)
    return any("v" in f.lower() for f in flags)


def program(words):
    """The program a simple command runs, and its arguments: past `NAME=value` words, wrappers such as `env`
    and `nice -n 5`, shell keywords, and a path before the name."""
    i = 0
    while i < len(words):
        w = words[i]
        if ASSIGNMENT.match(w):
            i += 1
        elif os.path.basename(w) == "command" and looks_up(words[i + 1:]):
            return "command", words[i + 1:]
        elif os.path.basename(w) == "env":
            i += 1
            while i < len(words) and (words[i].startswith("-") or ASSIGNMENT.match(words[i])):
                i += 2 if words[i] in ENV_VALUE_OPTIONS else 1
        elif os.path.basename(w) in WRAPPERS:
            i += 1
            # A wrapper's own options and values: `env -i`, `nice -n 5`, `timeout 30`.
            while i < len(words) and (words[i].startswith("-") or words[i].replace(".", "").isdigit() or ASSIGNMENT.match(words[i])):
                i += 2 if words[i] in ("-n", "-u", "-s", "-k") else 1
        else:
            return os.path.basename(w), words[i + 1:]
    return None, []


def session_commands(target, bitbucket):
    """The orch.py subcommands a session may run, by its target: a worker's item, the Manager, or a Reviewer slot that
    runs review jobs on a Bitbucket run. Every other target names none."""
    if ITEM_TARGET.match(target or ""):
        return BB_WORKER_COMMANDS if bitbucket else WORKER_COMMANDS
    if target == "manager":
        return MANAGER_COMMANDS
    if bitbucket and target in REVIEW_SLOTS:
        return BB_REVIEW_JOB_COMMANDS
    return frozenset()


def orch_refusal(sub, allowed):
    may = ", ".join(sorted(allowed)) or "no orch.py command"
    return (f"`orch.py {sub}` isn't one of this session's commands; it may run {may}. Write what you need in your "
            "question file: a status note reaches nobody.")


def clears_environment(words):
    """Whether a simple command runs `env` with an empty environment: `env -i`, `env -`, `env --ignore-environment`, or
    a cluster of short options with `i` in it, such as `env -vi`."""
    for i, w in enumerate(words):
        if os.path.basename(w) != "env":
            continue
        j = i + 1
        while j < len(words):
            a = words[j]
            if a in ("-", "-i", "--ignore-environment"):
                return True
            if a in ENV_VALUE_OPTIONS:
                j += 2
                continue
            if re.match(r"^-[^-uCS]", a) and "i" in a:
                return True
            if not (a.startswith("-") or ASSIGNMENT.match(a)):
                break
            j += 1
    return False


def orch_subcommand(name, args):
    """The orch.py subcommand a simple command runs, from `orch.py ...` or a Python that runs it, else None."""
    if name and PYTHON.match(name):
        i = 0
        while i < len(args) and args[i].startswith("-"):
            if args[i] in ("-c", "-m"):
                return None
            i += 2 if args[i] in PYTHON_VALUE_OPTIONS else 1
        if i >= len(args) or os.path.basename(args[i]) != "orch.py":
            return None
        args = args[i + 1:]
    elif name != "orch.py":
        return None
    i = 0
    while i < len(args) and args[i].startswith("-"):
        i += 2 if args[i] == "--dir" else 1
    return args[i] if i < len(args) else None


def git_refusal(args):
    i = 0
    while i < len(args) and args[i].startswith("-"):
        i += 2 if args[i] in GIT_VALUE_OPTIONS else 1
    if i >= len(args):
        return None
    sub, rest = args[i], args[i + 1:]
    refs = [a for a in rest if not a.startswith("-")]
    # `--ff-only` can't make a merge commit; `--abort` and `--continue` name no ref.
    if "--ff-only" in rest:
        return None
    if sub == "merge" and any(MAIN_REF.search(r) for r in refs):
        return MERGE_MAIN
    if sub == "pull":
        if any(a in ("--no-rebase", "--rebase=false") for a in rest):
            return "Never merge main into a branch through `git pull`. " + REBASE_HELP
        rebasing = any(a == "-r" or a.startswith("--rebase") for a in rest)
        if not rebasing and any(MAIN_REF.search(r) for r in refs):
            return "`git pull` of main merges it into the branch. " + REBASE_HELP
    return None


def gh_api_method(rest):
    """The HTTP method a `gh api` call uses: its `-X`/`--method`, else POST with a field, else GET."""
    for k, a in enumerate(rest):
        if a in ("-X", "--method") and k + 1 < len(rest):
            return rest[k + 1].upper()
        if a.startswith("--method="):
            return a.split("=", 1)[1].upper()
        if a.startswith("-X") and len(a) > 2:
            return a[2:].upper()
    fields = ("-f", "-F", "--field", "--raw-field", "--input")
    return "POST" if any(a in fields or a.startswith(tuple(f + "=" for f in fields[2:])) for a in rest) else "GET"


def graphql_text(rest):
    """What a `gh api graphql` call sends: its arguments, and the files its fields read (`query=@file`), as far as
    they can be read. Empty for any other call: a REST body that names a mutation is text, not a mutation."""
    if rest[:2] != ["api", "graphql"]:
        return ""
    parts = list(rest)
    for k, a in enumerate(rest):
        value = a.split("=", 1)[1] if "=" in a else ""
        if a == "--input" and k + 1 < len(rest):
            value = "@" + rest[k + 1]
        if value.startswith("@") and value != "@-":
            with contextlib.suppress(OSError):
                with open(os.path.expanduser(value[1:]), errors="replace") as fh:
                    parts.append(fh.read(1 << 20))
    return " ".join(parts)


def gh_refusal(args, merger, review_slot=False):
    i = 0
    while i < len(args) and args[i].startswith("-"):
        i += 2 if args[i] in GH_VALUE_OPTIONS else 1
    rest = args[i:]
    text = " ".join(rest)
    if not review_slot and (rest[:2] == ["pr", "comment"] and any(a.startswith(("--edit-last", "--delete-last"))
                                                                   for a in rest)):
        return NO_REVIEW_EDIT
    if rest[:2] == ["pr", "merge"] and not merger:
        return NO_MERGE
    if rest[:2] == ["pr", "update-branch"]:
        return NO_UPDATE
    if rest[:2] == ["pr", "edit"] and re.search(r"--add-reviewer[=\s]+\S*copilot", text, re.I):
        return NO_COPILOT
    if rest[:1] == ["api"]:
        if MERGE_API.search(text) and not merger:
            return NO_MERGE
        if UPDATE_API.search(text):
            return NO_UPDATE
        if re.search(r"requested_reviewers", text) and re.search(r"copilot", text, re.I):
            return NO_COPILOT
        if not review_slot and (REVIEW_EDIT_MUTATION.search(graphql_text(rest)) or (
                gh_api_method(rest) in ("PATCH", "PUT", "DELETE")
                and any(REVIEW_EDIT_PATH.search(a) for a in rest if not a.startswith("-")))):
            return NO_REVIEW_EDIT
    return None


def holds_review_job(run_dir, target):
    """Whether `target`, the session's own target from its launch environment, is a Reviewer slot whose record holds
    a running review job. A worker's target is its item, never a slot, whatever its commands set."""
    if target not in REVIEW_SLOTS or not run_dir:
        return False
    try:
        with open(os.path.join(run_dir, "roles", f"{target}.json")) as fh:
            rec = json.load(fh)
    except (OSError, ValueError):
        return False
    return isinstance(rec, dict) and isinstance(rec.get("job"), dict)


def runs_program(name, args, names):
    """Whether a simple command runs one of the programs `names`: by its own name, or as the script a shell or an
    interpreter runs."""
    if not names:
        return False
    if name in names:
        return True
    if name in SHELLS and shell_script(args) is not None:
        return False  # `bash -c '...'` holds commands, not a script's name: `refusal` reads them
    if name in SCRIPT_RUNNERS or (name and PYTHON.match(name)):
        script = next((a for a in args if not a.startswith("-")), "")
        return os.path.basename(script) in names
    return False


def named_in_text(command, names):
    """Whether unreadable shell text names one of the programs `names` as a word."""
    return any(re.search(rf"(?:^|[\s/;&|(]){re.escape(n)}(?=$|[\s;&|)])", command) for n in names)


def shell_script(args):
    """The script `bash -c <script>` runs, whatever its flags look like (`-lc`, `-euo pipefail -c`), or None."""
    i, runs = 0, False
    while i < len(args):
        a = args[i]
        if re.fullmatch(r"[-+][A-Za-z]+", a):
            runs = runs or (a[0] == "-" and "c" in a)
            i += 1 + a.lower().count("o")  # `-o` and `-O` each take the next word
        elif a in ("--rcfile", "--init-file"):
            i += 2
        elif a.startswith("-"):
            i += 1
        else:
            break
    if runs and i < len(args):
        return args[i]
    return args[args.index("-c") + 1] if "-c" in args[:-1] else None


def starts_agent(name, args):
    """Whether a simple command starts an agent session, rather than asking a CLI for its version or help."""
    if name in PACKAGE_RUNNERS:
        runs = PACKAGE_RUNNERS[name]
        at = 0 if runs is None else next((i + 1 for i, a in enumerate(args) if a in runs), len(args))
        runner = args[at:args.index("--", at)] if "--" in args[at:] else args[at:]
        target = next((w for w in args[at:] if not w.startswith("-")), "")  # what it runs; the rest are its arguments
        return any(p in w for w in runner for p in AGENT_PACKAGES) or target in AGENT_PROGRAMS
    return runs_program(name, args, AGENT_PROGRAMS) and not (args and set(args) <= {"--version", "-v", "-V", "--help", "-h"})


def notify_programs(cfg):
    """The programs of the run's `notify.command` and `notify.replies_command`: each list's first word, or the script
    it runs when that word is a shell or an interpreter, by file name."""
    conf = cfg.get("notify") if isinstance(cfg, dict) else None
    names = set()
    for key in ("command", "replies_command"):
        argv = conf.get(key) if isinstance(conf, dict) else None
        if not (isinstance(argv, list) and argv and all(isinstance(a, str) and a for a in argv)):
            continue
        first = os.path.basename(argv[0])
        if first in SCRIPT_RUNNERS or PYTHON.match(first) or first == "env":
            first = os.path.basename(next((a for a in argv[1:] if not a.startswith("-") and not ASSIGNMENT.match(a)), ""))
        if first:
            names.add(first)
    return names


def bitbucket_text_refusal(command, merge_names, may_review=False):
    """With `forge: bitbucket`: refusals read from the command's text, which a quote or a variable can't hide."""
    if REVIEW_COMMAND_TEXT.search(command) and not may_review:
        return NO_REVIEW_POST
    if "api.bitbucket.org" in command and BB_RISKY_API.search(command):
        return NO_BB_MERGE
    if CREDENTIAL_FILES.search(command):
        return NO_CREDENTIAL
    if words_of(command) is None:
        if GIT_CREDENTIAL_TEXT.search(command):
            return NO_CREDENTIAL
        if named_in_text(command, merge_names):
            return NO_BB_MERGE
    return None


def bitbucket_word_refusal(name, args, merge_names, may_review=False):
    """With `forge: bitbucket`: a queue command of the repository's own, a read of the Git credential, or a review
    post from a session that holds no review job."""
    if not may_review and REVIEW_COMMANDS & set(args):
        return NO_REVIEW_POST
    if runs_program(name, args, merge_names):
        return NO_BB_MERGE
    if name == "git":
        i = 0
        while i < len(args) and args[i].startswith("-"):
            i += 2 if args[i] in GIT_VALUE_OPTIONS else 1
        sub, rest = (args[i], args[i + 1:]) if i < len(args) else ("", [])
        if sub == "credential" and rest[:1] in (["fill"], ["get"]):
            return NO_CREDENTIAL
        if sub.startswith("credential-") and "get" in rest:
            return NO_CREDENTIAL
    if name and name.startswith("git-credential-") and "get" in args:
        return NO_CREDENTIAL
    return None


def manager_refusal(command, run_dir):
    """The Manager may run one thing: its wrapper, `<run folder>/bin/manager`, as one simple command. Its harness is set
    to allow only that too, but a user's own saved approvals could widen the harness; this holds either way."""
    wrapper = os.path.realpath(os.path.join(run_dir or "", "bin", "manager"))
    parts = words_of(command)
    if not run_dir or parts is None or len(parts) != 1 or SESSION_VARS.search(command):
        return NO_MANAGER_SHELL
    words = parts[0]
    if not words or os.path.realpath(words[0]) != wrapper or any(w in ("$(", "`") or "$(" in w or "`" in w for w in words):
        return NO_MANAGER_SHELL
    return None


def refusal(command, target, depth=0, bitbucket=None, run_dir="", notify=frozenset()):
    """The reason to refuse a shell command, or None to let it run. `bitbucket` is the run's `bitbucket` config
    when its forge is Bitbucket: its refusals hold for every session, the Merger's too. Only a Reviewer slot that
    holds a running job may run `bb-review` or `bb-resolve`; orch.py checks the rest of the job itself. In every run,
    a session may not clear its environment, may run only the orch.py commands its brief names, and may not run the
    programs named in `notify` (`notify_programs`)."""
    command = command or ""
    if target == "manager":
        return manager_refusal(command, run_dir)
    merger = target == "merger"
    merge_names = {os.path.basename(str(c)) for c in (bitbucket or {}).get("merge_commands") or [] if c}
    may_review = bitbucket is not None and holds_review_job(run_dir, target)
    allowed = session_commands(target, bitbucket is not None)
    if SESSION_VARS.search(command):
        return NO_SESSION_VARS  # in every run: dropping ORCH_TARGET in a child would make orch.py take it for the orchestrator
    if bitbucket is not None:
        reason = bitbucket_text_refusal(command, merge_names, may_review)
        if reason:
            return reason
    parts = words_of(command)
    if parts is None:
        for pattern, reason in RAW:
            if pattern.search(command) and not (merger and reason == NO_MERGE) \
                    and not (target in REVIEW_SLOTS and reason == NO_REVIEW_EDIT):
                return reason
        return NO_NOTIFY if named_in_text(command, notify) else None
    for words in map(expand_env, parts):
        if clears_environment(words):
            return NO_ENV_CLEAR
        name, args = program(words)
        reason = None
        if bitbucket is not None:
            reason = bitbucket_word_refusal(name, args, merge_names, may_review)
        if reason:
            return reason
        if runs_program(name, args, notify):
            return NO_NOTIFY
        if starts_agent(name, args):
            return NO_AGENT
        sub = orch_subcommand(name, args)
        if sub is not None and sub not in allowed:
            return orch_refusal(sub, allowed)
        if name == "git":
            reason = git_refusal(args)
        elif name == "gh":
            reason = gh_refusal(args, merger, target in REVIEW_SLOTS)
        elif depth < 3 and name in SHELLS and (script := shell_script(args)) is not None:
            reason = refusal(script, target, depth + 1, bitbucket, run_dir, notify)
        elif depth < 3 and name == "eval":
            reason = refusal(" ".join(args), target, depth + 1, bitbucket, run_dir, notify)
        if reason:
            return reason
    return None


def run_config(run_dir):
    """The run's config.json, or {} when it can't be read."""
    try:
        with open(os.path.join(run_dir, "config.json")) as fh:
            cfg = json.load(fh)
    except (OSError, ValueError):
        return {}
    return cfg if isinstance(cfg, dict) else {}


def bitbucket_settings(run_dir, cfg=None):
    """The run's `bitbucket` config when its forge is Bitbucket, else None. A config that can't be read is no
    Bitbucket run: the GitHub refusals still hold."""
    cfg = run_config(run_dir) if cfg is None else cfg
    if cfg.get("forge") != "bitbucket":
        return None
    bb = cfg.get("bitbucket")
    return bb if isinstance(bb, dict) else {}


# The collection a `gh api` POST adds a comment to: an issue's conversation, or a PR's review comments.
COMMENTS_PATH = re.compile(r"/?repos/([\w.-]+/[\w.-]+)/(?:issues|pulls)/(\d+)/comments")
CREATED_URL = re.compile(r"https://github\.com/([\w.-]+/[\w.-]+)/pull/(\d+)#(issuecomment|discussion_r)-?(\d+)")


def posted_comment(command, text):
    """The comment a worker's own command created, as {repo, pr, kind, id}, or None. The command, read as the shell
    reads it, must run exactly one `gh` call besides `gh auth`, and that call must post: `gh pr comment`, or a `gh api`
    POST to a comments collection. Only the created object counts: `gh pr comment` prints its new comment's address as
    its whole last line, and `gh api` prints the created object, whose top-level `html_url` and `id` name it. A link
    inside a body, a read, or anything else names nothing, so nobody else's comment is ever taken for the worker's."""
    parts = words_of(command or "")
    if parts is None:
        return None
    calls, posting = 0, []
    for words in parts:
        name, args = program(words)
        if name != "gh":
            continue
        i = 0
        while i < len(args) and args[i].startswith("-"):
            i += 2 if args[i] in GH_VALUE_OPTIONS else 1
        rest = args[i:]
        if rest[:1] == ["auth"]:
            continue
        calls += 1
        if rest[:2] == ["pr", "comment"]:
            posting.append(("pr", None, rest[2] if len(rest) > 2 and rest[2].isdigit() else None))
        elif rest[:1] == ["api"] and gh_api_method(rest) == "POST":
            path = next((m for m in (COMMENTS_PATH.fullmatch(a) for a in rest[1:]) if m), None)
            if path:
                posting.append(("api", path.group(1), path.group(2)))
    if calls != 1 or len(posting) != 1:
        return None
    how, repo, named = posting[0]
    text = (text or "").strip()
    if how == "pr":
        url = CREATED_URL.fullmatch(text.splitlines()[-1].strip() if text else "")
    else:
        try:
            obj = json.loads(text)
        except ValueError:
            return None
        url = CREATED_URL.fullmatch(str(obj.get("html_url") or "")) if isinstance(obj, dict) else None
        if url and (obj.get("id") != int(url.group(4)) or url.group(1) != repo):
            url = None
    if not url or (named and int(named) != int(url.group(2))):
        return None
    return {"repo": url.group(1), "pr": int(url.group(2)), "kind": url.group(3), "id": int(url.group(4))}


def response_text(data):
    """The tool's own output in a PostToolUse payload, without its input: a PR address quoted in a command's
    `--body` must not count as the PR it opened."""
    resp = data.get("tool_response", data.get("toolResult", data.get("tool_result")))
    if isinstance(resp, dict):
        return "\n".join(str(resp.get(k) or "") for k in ("stdout", "output", "result", "textResultForLlm", "content"))
    return str(resp or "")


def append(run_dir, target, record):
    folder = os.path.join(run_dir, "events")
    os.makedirs(folder, mode=0o700, exist_ok=True)
    line = json.dumps(record, separators=(",", ":"))
    if len(line) > MAX_LINE:
        record = {k: record[k] for k in ("ts", "event", "session") if k in record}
        line = json.dumps(record, separators=(",", ":"))
    # O_APPEND puts each short write at the end in one step, so lines from parallel hooks don't interleave.
    fd = os.open(os.path.join(folder, f"{target}.ndjson"), os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
    try:
        os.write(fd, (line + "\n").encode())
    finally:
        os.close(fd)


def record_thread(run_dir, session, thread):
    """Add the id Codex chose for this session's thread to `<run>/threads/<session>`; orch.py resumes the last one and
    counts the spend of all."""
    folder = os.path.join(run_dir, "threads")
    os.makedirs(folder, mode=0o700, exist_ok=True)
    fd = os.open(os.path.join(folder, session), os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
    try:
        os.write(fd, (thread + "\n").encode())
    finally:
        os.close(fd)


def main(argv, stdin, env, out):
    event = argv[1] if len(argv) > 1 else ""
    run_dir, target = env.get("ORCH_RUN_DIR", ""), env.get("ORCH_TARGET", "")
    if event not in EVENTS or not run_dir or not os.path.isdir(run_dir) or not TARGET_RE.match(target):
        return 0
    raw = stdin.read()
    try:
        data = json.loads(raw or "{}")
    except ValueError:
        data = {}
    if not isinstance(data, dict):
        data = {}
    record = {"ts": stamp(), "event": event, "session": str(data.get("session_id") or data.get("sessionId") or "")[:64]}
    own = env.get("ORCH_SESSION", "")
    if UUID.fullmatch(own):
        thread, record["session"] = record["session"], own
        if event == "session-start" and UUID.fullmatch(thread):
            record_thread(run_dir, own, thread)
    tool_input = data.get("tool_input") or data.get("toolArgs") or {}
    command = tool_input.get("command", "") if isinstance(tool_input, dict) else ""

    if event == "pre-bash":
        cfg = run_config(run_dir)
        reason = refusal(command, target, bitbucket=bitbucket_settings(run_dir, cfg), run_dir=run_dir,
                         notify=notify_programs(cfg))
        if reason:
            out.write(json.dumps({"hookSpecificOutput": {
                "hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": reason}}))
            record["denied"] = reason[:120]
            append(run_dir, target, record)
        # Every allowed command would otherwise write a line; only refusals are worth keeping.
        return 0
    if event == "session-start":
        source = str(data.get("source") or "")[:20]
        record["source"] = source
        brief = env.get("ORCH_BRIEF", "")
        if source in ("compact", "resume", "clear") and brief:
            status = os.path.join(run_dir, "status", f"{target}.json")
            context = (
                f"You are an orchestrated session for {'#' + target if target.isdigit() else target}. "
                f"Your brief is {brief}" + (f"; your status file is {status}" if ITEM_TARGET.match(target) else "")
                + ". Re-read the brief only if you no longer know your next step."
            )
            out.write(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": context}}))
    elif event == "notification":
        record["type"] = str(data.get("notification_type") or data.get("type") or "")[:40]
        record["message"] = str(data.get("message") or "")[:200]
    elif event == "post-bash":
        bitbucket = bitbucket_settings(run_dir) is not None
        posted = None if bitbucket else posted_comment(command, response_text(data))
        if posted:
            record["posted"] = posted
            append(run_dir, target, record)
            return 0
        if bitbucket:
            # The repository's own PR tool, whatever its name: a command that creates a PR.
            if not (re.search(r"\bcreate\b", command) and re.search(r"\b(?:pr|pull-?requests?)\b", command, re.I)):
                return 0
        elif not re.search(r"\bgh\s+pr\s+create\b", command):
            return 0
        # `gh pr create` prints the new PR's address as its last line.
        found = (BB_PR_URL if bitbucket else PR_URL).findall(response_text(data))
        if not found:
            return 0
        record["pr_repo"], record["pr"] = found[-1][0], int(found[-1][1])
    append(run_dir, target, record)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv, sys.stdin, os.environ, sys.stdout))
    except Exception:  # noqa: BLE001 - a hook must never stop the session it observes
        sys.exit(0)
