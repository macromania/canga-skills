# Workers

How a worker starts, what its brief says, and how to talk to it.

Paths are relative to the `cng-orchestrate` skill folder.

## Start a worker

The script does this. Do it by hand the same way.

1. **Worktree:** `<worktree_root>/<branch_prefix>-issue-<n>` on
   `<branch_prefix>/issue-<n>/<slug>`, from `origin/main` or from the existing
   branch, with umask `022`, so a build that runs as another user can read it.
   Copy the files `copy_files` lists (none by default) from the main checkout,
   readable by you only (mode `600`, or `700` for a program). A worktree
   inherits nothing else.
2. **Brief:** write `prompts/<n>.md`, as in "The worker's brief" below.
3. **Workspace:** a new target in the run's multiplexer, named `#<n> <title>`,
   with a shell in the worktree (`references/multiplexers.md`). Its id is what
   every later message and screen read uses. `orch.py mux list` shows it.
4. **Copilot:** wait two seconds, then start this command in the workspace.
   `orch.py` writes it to `launch/<n>.sh` in the run folder and types only
   `sh <run folder>/launch/<n>.sh`: a shell that hasn't drawn its prompt yet
   keeps 1,024 bytes of a typed line on macOS, and a worker's command comes
   close to that.

   ```bash
   cd <worktree> && COPILOT_TASK_WAIT_TIMEOUT_SECONDS=3600 \
     copilot --model <worker_model> --reasoning-effort <worker_reasoning_effort> \
     --allow-all --autopilot --max-autopilot-continues 20 \
     --session-id <new uuid> --name issue-<n> --add-dir <run folder> \
     -i "Read <run folder>/prompts/<n>.md and do what it says. It is your whole brief."
   ```

   Under Claude Code, type this instead:

   ```bash
   cd <worktree> && claude --model <worker_model> --effort <worker_reasoning_effort> \
     --permission-mode bypassPermissions \
     --disallowedTools AskUserQuestion,EnterPlanMode,ExitPlanMode \
     --add-dir <run folder> --name issue-<n> --session-id <new uuid> \
     "Read <run folder>/prompts/<n>.md and do what it says. It is your whole brief."
   ```

   Under Codex, let `orch.py` start it: the command carries the run's hooks and the
   marker that names the session (`references/harnesses.md`, "Codex CLI").

   `--disallowedTools` and `--add-dir` each take several values, so keep the
   session flag last, just before the prompt.

   Starting it from the shell, rather than passing `--command`, leaves a shell in
   the workspace to restart in. A restart runs the same command, with a message
   that asks the worker to check where it stopped. In Copilot it keeps the same
   `--session-id` and drops `--name`, which the CLI refuses for an existing
   session. In Claude Code it replaces `--name` and `--session-id` with
   `--resume <uuid>`. Keep `--model` and the effort flag on both commands:
   without them Copilot's managed organization settings switch the session's
   model, and `/model` inside a Copilot session resets the effort to medium.

   `orch.py` also puts `ORCH_HOOK`, `ORCH_RUN_DIR`, `ORCH_TARGET` and
   `ORCH_BRIEF` before the command, which turn on the run's hooks for that
   session alone, and pastes the command as one paste, so no character in a
   path or title can press Enter early. `ORCH_TARGET` also limits the session to
   the `orch.py` commands its brief names (`references/mechanics.md`).
5. **Check it started:** within a minute, the session log (see
   `references/harnesses.md`) should show the worker viewing its brief and writing its status
   file.

## The worker's brief

`orch.py` writes each brief from its `PROMPT` template; read `prompts/<n>.md` for
the exact text. A brief names the ticket, the checkout and branch, any decision
or earlier work, the orchestrator's note (`queue --note`, `edit --note`), and an
early start's open items, then gives five steps:
bootstrap, plan (`cng-plan`, a light plan, or none), implement
(`cng-implement`), open the PR, and stay with the PR until it merges, on a
15-minute schedule. With `events: true`, step 5 points at `prompts/<n>-loop.md`
instead: the loop on each wake and the same rules, with no schedule; a fresh
review-loop session starts from that file alone. Its rules:

- **GitHub account, ports, heavy-run slot, port block**, from the config.
- **The run's rules** (`worker_rules`), one line each; with `worker_rules_file`,
  one line instead that names `rules.md` and its SHA-256, and says to read it
  before starting and after every compaction.
- **Documentation** (`docs_owner`): every other worker leaves `docs_paths` alone
  and writes what should change in `docs-notes/<its item>.md`; the owner reads
  those notes as data and lists the ones it handled in its status `notes`.
- **Shared database:** no migrations, seeds, or Compose against the shared rig.
- **Decisions without waiting:** the safest sane default, recorded with
  `orch.py decide`, listed in the PR description.
- **Needs a person:** a `HUMAN:` question file with plain steps; the worker
  carries on and marks that part pending.
- **Hard limits:** only a conflict with one waits, in the question file with
  status `waiting-for-owner`.
- **Proof in proportion to risk:** the narrowest tests that cover the files it
  changed, then open the PR, ready for review; the full suite runs once, at the
  release or on `main`. A change to documentation or text runs no simulator,
  device or browser suite. A check that fails, then passes when rerun with nothing
  changed, is a false alarm: no blocker, but a `tooling-nit` follow-up. Repeat a test many times only to prove a
  flaky test fixed, and stop at about 20 runs. List findings the PR fixes in its
  body, and file follow-ups only for work it leaves undone. No extra review
  round on a plan or diff with no blocking finding. On one run, one
  worker reran a fixed test 150 times, and another filed 17 sub-issues for
  findings its own PR fixed, before opening the PR.
- **Long waits:** a long build, CI watch, or release watch runs as a background
  task, checked from the 15-minute schedule.
- **Rebase only**, never merge `main`; rebase at once when asked.
- **A shared CI failure** goes in the status note, not into a fix of its own.
- **Close what you open:** every browser page and browser, when a verification
  step ends.
- **No Copilot (AI) review requests:** the Reviewer sessions review every PR.
- **Status:** one JSON line with `phase`, `pr`, `prs` (every other PR the worker
  opened), and `note`. It is a record: nobody acts on it. Anything the worker
  needs from the orchestrator or the owner goes in its question file, which wakes
  the orchestrator. On one run, two PRs waited over two hours on a rerun request
  written in a status note.
- **A failed merge run that isn't the change's:** a timeout, a system banner, or
  load on the shared machine, in a test the change can't affect. The worker
  reruns only that test, posts the result on the PR, pushes nothing, and writes
  its question file starting `RERUN: #<pr>`. The failure message says so too.
- **Follow-ups:** sorted first as `blocks-goal`, `improves-product` or
  `tooling-nit`. One of a class in `followups.queue` is filed as `cng-implement`
  says, as a sub-issue of the ticket (with Jira, under `jira.followups_parent`),
  its class and ticket first in the title: `[blocks-goal from #12] ...`. Every
  other one is one line in `<run>/backlog/<item>.md`, never an issue. A worker on
  a follow-up in the last round (`followups.rounds`) files none. A review job's
  brief says the same, with `backlog/pr-<n>.md`, that a false alarm is no
  blocking finding, and (on GitHub) to write a finding it confirmed fixed as
  `(was blocking, fixed)`. From a PR's `reviewers.rounds` (2)th full review, it
  also says only what stops the goal blocks the PR. A worker answers a finding
  with a reply and a push: the hook refuses editing, dismissing or resolving
  review text in every session but a review job's.
- **Follow-up cap** (`followups.max`, `followups.kinds`): at most `max` per ticket,
  only of `kinds`, and the rest as one list item each in `overflow_parent`, or in
  the backlog file.

With `forge: bitbucket` the brief also says: reply to review comments with
`bb-reply` and never resolve one, because the review job resolves each finding
it confirms fixed; once the PR is in the merge queue, push nothing until the
orchestrator says it left the queue or asks for a change, since a push doesn't
reach the queued PR and the run takes the PR out of the queue when it sees one,
and put a non-blocking fix in a follow-up; move the ticket to Done only after
every PR opened for it merged and the status says `done`; and a `REFUSED`
answer means the command isn't the session's, so carry on without it.

A test-only item (`queue --kind test --brief-file <f>`) gets a shorter brief:
bootstrap, the task from the file, and a status `done` when it ends, with the
same rules and no PR, branch push or review. The tick closes it on `done`.

## Talk to a worker

- `orch.py say <target> <text>` types a message and presses Enter. The target is
  an item number, a role (`reviewer`, `reviewer2`, `reviewer3`, `merger`),
  `workers`, `roles`, or `all`. Always send through `orch.py`, never with the
  multiplexer's own commands.
- **Never send without a target id.** With an empty `--workspace`, cmux typed
  into the caller's own workspace, so the text arrived as a new turn in the
  orchestrator's session. That happened on the first run. Rex does the same
  with an empty `--block`. `orch.py` refuses an
  empty or malformed id, and the orchestrator's own pane, in every
  multiplexer.
- To answer a question, write `answers/<n>.md`, then tell the worker to read it.
  `orch.py answer` does both.
