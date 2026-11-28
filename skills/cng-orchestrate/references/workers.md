# Workers

How a worker starts, what its brief says, and how to talk to it.

Paths are relative to the `cng-orchestrate` skill folder.

## Start a worker

The script does this. Do it by hand the same way.

1. **Worktree:** `<worktree_root>/<branch_prefix>-issue-<n>` on
   `<branch_prefix>/issue-<n>/<slug>`, from `origin/main` or from the existing
   branch. Copy the files `copy_files` lists (none by default) from the main
   checkout. A worktree inherits nothing else.
2. **Brief:** write `prompts/<n>.md`, as in "The worker's brief" below.
3. **Workspace:** `cmux workspace create --name "#<n> <title>" --cwd <worktree>`.
   It prints only `OK workspace:<n>`, whatever `--id-format` says, so look the
   UUID up in `cmux --id-format both workspace list`. The list can lag a fresh
   create by a moment; look again for a few seconds before giving up.
4. **Copilot:** wait two seconds, then type this into the workspace and press
   Enter:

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

   `--disallowedTools` and `--add-dir` each take several values, so keep the
   session flag last, just before the prompt.

   Typing it into the shell, rather than passing `--command`, leaves a shell in
   the workspace to restart in. A restart runs the same command, with a message
   that asks the worker to check where it stopped. In Copilot it keeps the same
   `--session-id` and drops `--name`, which the CLI refuses for an existing
   session. In Claude Code it replaces `--name` and `--session-id` with
   `--resume <uuid>`. Keep `--model` and the effort flag on both commands:
   without them Copilot's managed organization settings switch the session's
   model, and `/model` inside a Copilot session resets the effort to medium.

   `orch.py` also puts `ORCH_HOOK`, `ORCH_RUN_DIR`, `ORCH_TARGET` and
   `ORCH_BRIEF` before the command, which turn on the run's hooks for that
   session alone, and pastes the command (`cmux send --paste`), so no character
   in a path or title can press Enter early.
5. **Check it started:** within a minute, the session log (see
   `references/harnesses.md`) should show the worker viewing its brief and writing its status
   file.

## The worker's brief

`orch.py` writes each brief from its `PROMPT` template; read `prompts/<n>.md` for
the exact text. A brief names the ticket, the checkout and branch, any decision
or earlier work, and an early start's open items, then gives five steps:
bootstrap, plan (`cng-plan`, a light plan, or none), implement
(`cng-implement`), open the PR, and stay with the PR until it merges, on a
15-minute schedule. With `events: true`, step 5 points at `prompts/<n>-loop.md`
instead: the loop on each wake and the same rules, with no schedule; a fresh
review-loop session starts from that file alone. Its rules:

- **GitHub account, ports, heavy-run slot, port block**, from the config.
- **Shared database:** no migrations, seeds, or Compose against the shared rig.
- **Decisions without waiting:** the safest sane default, recorded with
  `orch.py decide`, listed in the PR description.
- **Needs a person:** a `HUMAN:` question file with plain steps; the worker
  carries on and marks that part pending.
- **Hard limits:** only a conflict with one waits, in the question file with
  status `waiting-for-owner`.
- **Proof in proportion to risk:** the narrowest checks that cover the change,
  then open the PR, ready for review. Repeat a test many times only to prove a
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
  opened), and `note`.
- **Follow-up issues:** as `cng-implement` says, as sub-issues of the ticket.

## Talk to a worker

- `orch.py say <target> <text>` types a message and presses Enter. The target is
  an item number, a role (`reviewer`, `reviewer2`, `reviewer3`, `merger`),
  `workers`, `roles`, or `all`. By hand: `cmux send --workspace <uuid> "<text>"`,
  then `cmux send-key --workspace <uuid> Enter`.
- **Never send without a workspace UUID.** With an empty `--workspace`, cmux
  types into the caller's own workspace, so the text arrives as a new turn in the
  orchestrator's session. That happened on the first run. Refuse to send to
  `$CMUX_WORKSPACE_ID` as well. `orch.py` refuses both.
- To answer a question, write `answers/<n>.md`, then tell the worker to read it.
  `orch.py answer` does both.
