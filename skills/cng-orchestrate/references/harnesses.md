# Copilot CLI or Claude Code

How a run differs between the two harnesses, and what to check before the first Claude Code run.

Paths are relative to the `cng-orchestrate` skill folder.

## Copilot CLI or Claude Code

`harness` in the config names the CLI that every worker, Reviewer, and Merger
runs in: `copilot`, the default, or `claude`. The orchestrator itself may run in
either. The multiplexer workspaces, worktrees, briefs, and run files work the
same way in both. What differs:

| | Copilot CLI | Claude Code |
|---|---|---|
| Launch | `copilot --model claude-opus-5.5 --reasoning-effort xhigh --allow-all --autopilot ... -i "<prompt>"` | `claude --model claude-opus-5-5 --effort xhigh --permission-mode bypassPermissions --disallowedTools AskUserQuestion,EnterPlanMode,ExitPlanMode ... "<prompt>"` |
| Restart | the same `--session-id`, without `--name` | `--resume <id>`, with every flag again: a resume keeps neither the permission mode nor `--add-dir` |
| Stopping a session (`switch-model`, `fresh-session`) | `/exit` | SIGTERM to the session's own processes: `/exit` opens a dialog about the running scheduled task, and `--resume` restores the task after a SIGTERM |
| Session log | `~/.copilot/session-state/<id>/events.jsonl` | `~/.claude/projects/<folder>/<id>.jsonl`, where the folder is the start directory with each non-alphanumeric character replaced by `-`; sub-agents write to `<id>/subagents/` beside it |
| Proof a schedule exists | a `session.schedule_created` event with no later `session.schedule_cancelled` | a `CronCreate` tool call with no later `CronDelete` |
| Hooks | a checkout's `.claude/settings.local.json`, under Claude Code's event names; `Notification` doesn't run | a checkout's `.claude/settings.local.json`, every event |
| Recurring prompt | `manage_schedule`, interval `5m` | `CronCreate`, cron `*/5 * * * *`, recurring. It deletes itself seven days after it's created |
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
- A repository's `PreToolUse` hooks in `.claude/settings.json` run in every
  Claude Code session, bypass mode included. They may refuse some commands that
  Copilot workers ran.
- The plan and review steps call two agents, `rubber-duck` and `security-review`.
  Copilot has both built in; Claude Code has them only when they are installed
  as `~/.claude/agents/rubber-duck.md` and `~/.claude/agents/security-review.md`.
  Without them, the skills fall back to general subagents given their review
  briefs, which is slower and less independent. Check before the first run.
