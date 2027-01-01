# Copilot CLI, Claude Code or Codex CLI

How a run differs between the harnesses, and what to check before the first Claude Code or Codex run.

Paths are relative to the `cng-orchestrate` skill folder.

## Copilot CLI or Claude Code

`harness` in the config names the CLI that every worker, Reviewer, and Merger
runs in: `copilot`, the default, `claude`, or `codex` ("Codex CLI" below). The
orchestrator itself may run in either of the first two. The multiplexer workspaces, worktrees, briefs, and run files work the
same way in both. What differs:

| | Copilot CLI | Claude Code |
|---|---|---|
| Launch | `copilot --model claude-opus-5.5 --reasoning-effort xhigh --allow-all --autopilot ... -i "<prompt>"` | `claude --model claude-opus-5-5 --effort xhigh --permission-mode bypassPermissions --disallowedTools AskUserQuestion,EnterPlanMode,ExitPlanMode ... "<prompt>"` |
| Restart | the same `--session-id`, without `--name` | `--resume <id>`, with every flag again: a resume keeps neither the permission mode nor `--add-dir` |
| Stopping a session (`switch-model`, `fresh-session`) | `/exit` | SIGTERM to the session's own processes: `/exit` opens a dialog about the running scheduled task, and `--resume` restores the task after a SIGTERM |
| Session log | `~/.copilot/session-state/<id>/events.jsonl` | `~/.claude/projects/<folder>/<id>.jsonl`, where the folder is the start directory with each non-alphanumeric character replaced by `-`; sub-agents write to `<id>/subagents/` beside it |
| Proof a schedule exists | a `session.schedule_created` event with no later `session.schedule_cancelled` | a `CronCreate` tool call with no later `CronDelete` |
| Hooks | a checkout's `.claude/settings.local.json`, under Claude Code's event names; `Notification` doesn't run | a checkout's `.claude/settings.local.json`, every event |
| Recurring prompt | `manage_schedule`, interval `5m` | `CronCreate`, cron `*/5 * * * *`, recurring. It deletes itself seven days after it's created. A Reviewer, Merger or worker whose schedule expires goes quiet, and the health check's nudge tells it to create the schedule again |
| Asking the user | `ask_user` | `AskUserQuestion` and plan mode, which `orch.py` turns off for every worker and role |
| Spend | AI credits, from `~/.copilot/session-store.db` | tokens, summed from the session logs and priced with `usage` |
| Run folder | `<session>/files/orch/` | a folder you make, such as `~/.claude/orch/<epic>-<date>/`: Claude Code gives a session no files folder |
| Role snapshots | each role's session files folder | `snapshot_root`, by default `<run folder>/snapshots/` |
| Model names | `claude-opus-5.5` | `claude-opus-5-5`, or an alias such as `opus` |

Under Claude Code, set `orchestrator_session` in the config: no environment
variable gives a session its own id. While the orchestrator runs, its log is the
newest file in `~/.claude/projects/<folder of the main checkout>/`, and the file
name is the id.

Before the first Claude Code run, start one worker and watch it:

- The first interactive start in bypass mode shows a warning, once per machine,
  with "No, exit" selected. Accept it by hand. Until someone does, every worker
  waits on it, and the tick reports `ATTENTION #<n>: a Claude Code dialog waits
  for a person`. `orch.py` won't type into a dialog, so no nudge gets through.
- A worktree takes its trust from the main checkout. With the main checkout
  trusted, a new worktree outside it started with no trust dialog.
- Bypass mode doesn't skip Claude Code's removal check. It asks a person
  before a delete it can't rule out, and that includes any shell command it
  can't fully parse, such as a `python3 - <<EOF` heredoc that only edits files.
  In a terminal the prompt denies the command after two minutes; after three
  unanswered prompts in a session, it denies the rest at once, with no prompt.
  No allow rule, `PreToolUse` hook or sandbox setting approves it, and
  `orch.py` never answers it. Copilot's `--allow-all` has no such check. The
  brief tells workers to edit with their edit tools and to run scripts from a
  file; the tick reads each denial from the session's log and reports it as
  `SAFETY_DENIED`. With the user's yes to `allow_unchecked_removals` (step 10),
  sessions start with `CLAUDE_CODE_EVEN_MORE_DANGEROUSLY_SKIP_PERMISSIONS=1`,
  which turns the check off in `bypassPermissions` mode only.
- A repository's `PreToolUse` hooks in `.claude/settings.json` run in every
  Claude Code session, bypass mode included. They may refuse some commands that
  Copilot workers ran.
- The plan and review steps call two agents, `rubber-duck` and `security-review`.
  Copilot has both built in; Claude Code has them only when they are installed
  as `~/.claude/agents/rubber-duck.md` and `~/.claude/agents/security-review.md`.
  Without them, the skills fall back to general subagents given their review
  briefs, which is slower and less independent. Check before the first run.

## Codex CLI

With `"harness": "codex"`, every worker and review job runs in Codex CLI. Tested with
version 0.180.0. Codex CLI has no recurring prompts, so nothing in the run may need one:

- The config needs `events: true`, `merge.enabled: true`, `gh_user` (on GitHub), and
  `pr_wake`, `hooks` and `reviewers.mode: jobs` at their defaults. Otherwise every start is
  refused with `CODEX_NOT_READY` and the reason.
- There's no long-lived Reviewer or Merger, and no Manager: skip that preflight question.
- The orchestrator runs in Copilot CLI or Claude Code, which can keep the watchdog schedule.

| | Codex CLI |
|---|---|
| Launch | `codex -c shell_environment_policy.set.ORCH_SESSION="<uuid>" ... --no-daemon --dangerously-bypass-approvals-and-sandbox --dangerously-bypass-hook-trust --model gpt-6.3-astra "<prompt>"` |
| Session id | Codex chooses its own thread id. The run keeps its uuid, in `ORCH_SESSION`; the hook adds the thread id to `threads/<uuid>` in the run folder |
| Restart | `codex resume ... <thread id>`, with every flag again. Without a recorded thread or its log, a new thread starts from the brief |
| Stopping a session | SIGTERM, as for Claude Code |
| Session log | `~/.codex/sessions/<yyyy>/<mm>/<dd>/rollout-<time>-<thread id>.jsonl`; a sub-agent has its own file, whose first line names the main thread as `session_id` |
| Hooks | on the launch command, so nothing is written into the checkout |
| Asking the user | `request_user_input`, which the brief forbids |
| Long waits | a background command that ends wakes nobody, so the worker waits inside its turn |
| Spend | tokens, summed from the logs and priced with `usage`. A ChatGPT plan bills no dollars per token, so a dollar budget there is an estimate. The orchestrator's own spend is added from its own CLI's records |
| Model names | `gpt-6.3-astra`; a `claude-` model is refused |
| Another Codex folder | `"worker_env": ["CODEX_HOME=<folder>"]` |

Before the first Codex run:

- **The user trusts the main checkout, once.** Codex asks before it works in a folder, even with
  its permission prompts off, and every worker would stop there. A worktree takes the main
  checkout's trust. Until `~/.codex/config.toml` says so, nothing starts. Ask the user to run
  `codex` in the main checkout and choose "Trust and continue". Never answer it or write it
  for them.
- **The repository's own Codex hooks run unreviewed.** The flag that lets the run's hooks run
  also runs the ones in the repository's `.codex/`, which Codex would otherwise ask the user to
  review. Say so in preflight step 10 when the repository has any.
- **Reviewer agents** `rubber-duck` and `security-review` are `~/.codex/agents/rubber-duck.toml`
  and `~/.codex/agents/security-review.toml`. Without them the skills fall back to general
  sub-agents.
- **Usage limits.** A ChatGPT plan has a five-hour and a weekly limit, and several workers
  share them. The footer of a worker's screen shows what is left.
