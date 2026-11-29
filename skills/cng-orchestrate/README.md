# cng-orchestrate

Takes every open sub-issue under one or more parent issues to a merged pull
request. It runs one coding agent per issue, each in its own
cmux workspace and git worktree, until nothing is left. It
writes no product code itself: it keeps the queue moving, takes sane defaults,
collects what only a person can do into one checklist, and cleans up behind each
merged ticket.

> **Read this first.** Workers run without permission prompts
> (`--allow-all` in Copilot CLI, `bypassPermissions` in Claude Code), in
> worktrees of your repository, using your `gh` login. Before anything starts,
> the orchestrator asks you one question, with a plain reason for each part,
> and waits for your answer:
>
> - **`allow_unattended_workers`:** may workers run as you with no prompts?
>   `orch.py` starts nothing until this is `true`.
> - **`allow_public_repo`:** asked only for a public repository, where anyone
>   can comment on the run's PRs and the agents read those comments.
> - **`copy_files`:** which files, such as `.env`, to copy into every worktree.
>   None by default, because every worker would hold those secrets.
>
> The orchestrator never sets these itself. Start with a small cap and watch
> the first worker.

## When to use it

Use it when an epic is broken into issues that agents can carry on their own,
and you want them worked in parallel, reviewed and merged with little attention
from you.

Don't use it for one issue: run [`cng-plan`](../cng-plan/) and
[`cng-implement`](../cng-implement/) yourself. For status updates on work in
progress, use [`cng-report`](../cng-report/).

## Install

The orchestrator briefs its workers with the other skills, so install them all
for your user profile (`-g`): workers run in worktrees of the target repository,
and they need to find the skills there.

```bash
npx skills add macromania/canga-skills -g \
  --skill cng-orchestrate --skill cng-plan --skill cng-implement \
  --skill cng-review-pr --skill cng-merge
```

## Use

```text
/cng-orchestrate parents #12 and #15, epic #3, Claude Code workers, at most three at once
```

1. **Preflight.** The orchestrator checks:
   - the Reviewer and Merger;
   - the branch rules;
   - the work, and what is already underway;
   - the machine and the disk;
   - the companion skills (`orch.py skills`).

   It reports the defaults it took, then asks you the one question above and
   waits. This is the only time the run waits for you up front.
2. **Workers.** It starts one worker per ticket. Each worker:
   1. plans with `cng-plan`, approving its own plan once both reviews pass;
   2. implements with `cng-implement`;
   3. opens a PR;
   4. stays with the PR until it merges.
3. **Review jobs.** A fresh Reviewer session reviews each PR head with
   `cng-review-pr`.
4. **Merging.** The script, or a `cng-merge` session, squash-merges each PR once
   CI passes and no blocking finding is open.
5. **The tick.** It runs every 10 minutes, or only when something happens, with
   `events: true`. It restarts stalled sessions, deals reviews, rebases conflicts,
   watches budgets and disk, and wakes the orchestrator only for lines that need
   judgment.
6. **Decisions.** Every decision is recorded, under an index issue or in a
   markdown log. Anything only a person can do goes on one human checklist.
   Apart from the first question, only a conflict with a hard limit waits for
   you.

At the end it reports:

- the PRs merged and the issues closed;
- the follow-ups;
- the decisions, for you to review;
- the human checklist;
- hours, lines changed, and AI spend.

## What it needs

- **macOS with cmux** running.
- **`gh`**, authenticated, on a repository that uses GitHub sub-issues.
- **Copilot CLI or Claude Code** for the workers (`harness` in the config).
- **Python 3.10+** for `scripts/orch.py`. It uses only the standard library.
- **Reviewer agents named `rubber-duck` and `security-review`**. Copilot CLI
  has them built in. On Claude Code, install them under `~/.claude/agents/`.
- **A run folder** outside any checkout, with a `config.json` started from
  `assets/config.example.json`.

## What's in the folder

| File | What it is |
|---|---|
| `SKILL.md` | The orchestrator's workflow |
| `references/preflight.md` | The checks before the first worker |
| `references/mechanics.md` | The run folder, every config key, what a tick does, every command |
| `references/workers.md` | How a worker starts, its brief, how to message it |
| `references/events.md` | Running on events instead of timers (`events: true`) |
| `references/harnesses.md` | What differs between Copilot CLI and Claude Code |
| `references/shared-resources.md` | Ports, heavy runs, memory, budgets |
| `references/tick.md` | How to act on each line a tick prints |
| `scripts/orch.py` | The mechanics: queue, workspaces, health, reviews, merges, budgets |
| `scripts/orch_hook.py` | The hook orchestrated sessions run, to report events |
| `assets/config.example.json` | A starting config |

## Eval status

Graded on 2026-11-29 with one trial per task: both tasks passed under Claude
Code (`cld`) and under Copilot CLI (`msc`). The results are in
[`evals/cng-orchestrate/results/`](../../evals/cng-orchestrate/results/). One trial is a smoke
check, not a pass rate.

The suite in [`evals/cng-orchestrate/`](../../evals/cng-orchestrate/)
covers preflight only. It checks that the orchestrator asks for missing parents
and an epic, and that it stops instead of starting workers when `cmux` or the
companion skills are missing.

The orchestration loop itself is covered by 195 unit tests in
[`tests/orchestrator/`](../../tests/orchestrator/). A full run needs a
disposable repository and remains a manual pilot.

## Known limits

- **macOS and cmux only:** workspaces, screens and nudges all go through cmux.
- **Five-hour usage limit:** Claude Code's limit can pause a long run. The
  `events: true` mode exists to keep each session's context small.
- **Seven-day schedules:** a Claude Code recurring task deletes itself after
  seven days, so recreate the tick's schedule before then.
