# cng-orchestrate

Takes every open sub-issue under one or more parent issues to a merged pull
request. It runs one coding agent per issue, each in its own terminal
workspace (cmux, tmux, herdr or Rex) and git worktree, until nothing is left. It
writes no product code itself: it keeps the queue moving, takes sane defaults,
collects what only a person can do into one checklist, and cleans up behind each
merged ticket.

> **Read this first.** Workers run without permission prompts
> (`--allow-all` in Copilot CLI, `bypassPermissions` in Claude Code,
> `--dangerously-bypass-approvals-and-sandbox` in Codex), in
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
> - **`allow_unchecked_removals`:** Claude Code only. Even in bypass mode,
>   Claude Code asks a person before a delete it can't rule out, or a shell
>   command it can't parse, and denies it after two minutes when nobody
>   answers. With yes, sessions start with
>   `CLAUDE_CODE_EVEN_MORE_DANGEROUSLY_SKIP_PERMISSIONS=1` and run those
>   commands unasked, as Copilot does. No by default.
> - **`allow_merge_without_ci`:** only with the scripted merge. With yes, a PR
>   skips CI and merges once its review passes and the orchestrator's own run
>   of your verification commands passes. That run uses the PR's head merged
>   with `main`, in a fresh worktree on your machine. You also choose how many
>   of those runs go at once. PRs that change CI still run it, and if `main`'s
>   own CI goes red, every PR goes back to CI. No by default.
>
> The orchestrator never sets these itself. The same message also asks four
> things that need no answer, each with a default: how the dashboard runs (on
> demand), which follow-ups beyond the goal become work (none), your spend
> budget (none; with one, the run pauses for your go-ahead at 50%, 80% and
> 100%), and whether to start a Manager (yes). Start with a small cap and watch
> the first worker.

## When to use it

Use it when an epic is broken into issues that agents can carry on their own,
and you want them worked in parallel, reviewed and merged with little attention
from you.

Don't use it for one issue: run [`cng-plan`](../cng-plan/) and
[`cng-implement`](../cng-implement/) yourself. For plain-language updates while
a run works, start [`cng-report`](../cng-report/) in another tab: the
orchestrator never runs it, and its first report reminds you it's there.

## Install

The orchestrator briefs its workers with the other skills, so install them all
for your user profile (`-g`): workers run in worktrees of the target repository,
and they need to find the skills there.

```bash
npx skills add macromania/canga-skills -g \
  --skill cng-orchestrate --skill cng-plan --skill cng-implement \
  --skill cng-review-pr --skill cng-merge
```

To install exactly the version you reviewed, pin a commit (or a tag) in the
address instead: `npx skills add https://github.com/macromania/canga-skills/tree/<commit> -g --skill ...`.
skills.sh's security audits flag this skill for what it is: unattended sessions
that act as you and read text other people wrote. The `skills` CLI may then ask
you to pass `--bypass-audit`; read the audits on
[its skills.sh page](https://skills.sh/macromania/canga-skills/cng-orchestrate)
first.

## Use

```text
/cng-orchestrate parents #12 and #15, epic #3, Claude Code workers, at most three at once
```

1. **Preflight.** The orchestrator checks:
   - the Reviewer and Merger;
   - the branch rules;
   - the work, and what is already underway;
   - the machine and the disk (`orch.py machine`);
   - one timed test run, which sets how many workers and heavy runs go at once
     (`orch.py time-tests`);
   - the terminal multiplexer, with a live probe (`orch.py mux check`);
   - the companion skills (`orch.py skills`).

   It reports the defaults it took, then asks you the question above, with the
   follow-up scope and the budget, and waits. This is the only time the run waits for you up front.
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
   judgment. It also checks that work moves. These wake the orchestrator:
   - a failed merge run nobody answered within 15 minutes;
   - a wait that holds other tickets while worker slots sit free;
   - nothing moving for 30 minutes.

   A worker whose PR waits on it is nudged with the reason. A worker that thinks a
   failure is a false alarm asks for a rerun with a `RERUN:` question, not in a
   status note nobody reads.
6. **Follow-ups.** Workers and reviews sort every follow-up as `blocks-goal`,
   `improves-product` or `tooling-nit`. By default only `blocks-goal` ones become
   work, for at most two rounds; the rest go in one backlog for you, an issue on a
   private repository and a file in the run folder on a public one.
7. **Testing sized to the change.** Workers run the narrowest tests that cover
   what they changed, and nothing heavy for a text-only change. A check that
   passes on a rerun is a false alarm, noted in the backlog, not a blocker.
   Merging without CI, the merge step verifies a PR once its review passes,
   runs only the commands that cover its files, and runs the full suite once on
   `main` before the run ends.
8. **The Manager** (default yes). One more session that
   does no ticket work. Every 10 minutes it checks that nothing waits unnoticed:
   if a worker, the orchestrator or you hasn't heard about something that has
   waited 10 minutes, it says so again, in fixed words. It also keeps the
   questions the orchestrator asks you. Open its tab to see what waits for you,
   and answer there. Its harness lets it run only its own commands.
9. **Decisions.** Every decision is recorded, under an index issue or in a
   markdown log. Anything only a person can do goes on one human checklist.
   Apart from the first question, only a conflict with a hard limit waits for
   you.
10. **Progress.** Every report starts with a table of the stories, the remaining
   stories, those in progress, PRs merged, PRs in review, AI spend against your
   budget, the estimated cost to finish and the ETA (`orch.py progress`). At 50%,
   80% and 100% of the budget nothing new starts until you say go on. There is also a read-only dashboard on 127.0.0.1. It
   shows the same numbers, the plan, the workers, each PR's stage, the Reviewers
   and the activity, in five dashboard types you switch between: executive,
   gamified, SaaS admin, matrix and intelligence (see [Dashboard](#dashboard)).
   Preflight asks whether the loop serves it for the whole run, or only on
   demand. On demand, every report ends with the command that starts it, which
   you paste into a terminal of your own.

At the end it reports:

- the PRs merged and the issues closed;
- the follow-ups, and the backlog of the rest;
- the decisions, for you to review;
- the human checklist;
- hours, lines changed, and AI spend.

## Stop a run

A run keeps these going until it finishes:

- the loop (with `events: true`) and the orchestrator's watchdog schedule;
- the Manager and its schedule;
- any Reviewer or Merger session;
- one session per worker;
- review jobs and local verifications, which end on their own within their time limits.

To stop early, tell the orchestrator to stop the run: it shuts everything down as
its "Finish" step says. By hand, from any terminal:

```bash
orch=~/.agents/skills/cng-orchestrate/scripts/orch.py  # wherever the skill is installed
python3 "$orch" --dir <run folder> loop stop
python3 "$orch" --dir <run folder> roles retire manager --stop  # and reviewer, merger, if recorded
python3 "$orch" --dir <run folder> mux cleanup
```

Then close each worker's tab, and end the orchestrator's session. A session's
schedules end with it. Worktrees and branches stay; `orch.py report` names the
worktrees left.

## Dashboard

A read-only page on your own machine shows the run as the loop last recorded it:

- the seven numbers;
- what waits on the orchestrator;
- the workers and their phases;
- each PR's stage;
- the plan;
- the Reviewers;
- the spend by model;
- the activity.

It answers only on 127.0.0.1, at a private address that changes each time it starts. You pick one of five dashboard types, or press 1 to 5. Each one leads with how far along the run is and when it should finish.

The screenshots show a synthetic run made by [`dashboard/demo/make_demo.py`](../../dashboard/demo/make_demo.py).

**Executive.** The finish time in a sentence, and a burn-up chart projected to it:

![Executive dashboard: 14 of 24 stories left, the finish time, a burn-up chart and the seven figures](../../dashboard/screenshots/executive.png)

**SaaS admin.** A side rail, the seven figures as tiles, and the PR pipeline:

![SaaS admin dashboard: figure tiles, a stories-done chart and the PR pipeline](../../dashboard/screenshots/saas.png)

**Gamified.** Each story is one segment of an experience bar, and the workers are the party:

![Gamified dashboard: level 10 of 24, an experience bar with a segment per story, and the party of workers](../../dashboard/screenshots/gamified.png)

**Matrix.** A terminal readout over code rain that runs faster with more workers:

![Matrix dashboard: green terminal readout of the seven figures over falling code](../../dashboard/screenshots/matrix.png)

**Intelligence.** A situation report beside a link chart of stories, PRs and what waits on what:

![Intelligence dashboard: a situation report and a link chart of the epic, its parents, stories and PRs](../../dashboard/screenshots/intel.png)

## What it needs

- **macOS, Linux or WSL**, with one of these terminal multiplexers:
  - **tmux** 3.1 or later, on any of them;
  - **herdr**, on macOS or Linux;
  - **Rex**, on macOS or Linux, which groups the run as tabs of one session;
  - **cmux**, on macOS.

  Preflight picks the one you're running inside, or the first one installed,
  and proves it works before any worker starts. For another multiplexer, such
  as zellij, WezTerm or kitty, the orchestrator writes an adapter for the run
  from `assets/mux_template.py`. It must pass the same probe, and you approve
  it before it is used.
- **`gh`**, authenticated, on a repository that uses GitHub sub-issues; or, for
  work in Jira Cloud and code in Bitbucket Cloud (`tracker: jira`,
  `forge: bitbucket`), these instead:
  - the Atlassian MCP server, signed in, for the orchestrator and every session;
  - a Git credential for `https://bitbucket.org`;
  - `curl`;
  - a merge queue on the main branch.
- **Copilot CLI, Claude Code or Codex CLI** for the workers (`harness` in the
  config), and one of the first two for the orchestrator itself.
  [`references/harnesses.md`](references/harnesses.md#codex-cli) says what a
  Codex run needs first.
- **Python 3.10+** for `scripts/orch.py`. It uses only the standard library.
- **Reviewer agents named `rubber-duck` and `security-review`**. Copilot CLI
  has them built in. On Claude Code, install them under `~/.claude/agents/`; on
  Codex, under `~/.codex/agents/`.
- **A run folder** outside any checkout, with a `config.json` started from
  `assets/config.example.json`.
- **A browser** on the same machine, if you want the dashboard.

## What's in the folder

| File | What it is |
|---|---|
| `SKILL.md` | The orchestrator's workflow |
| `references/preflight.md` | The checks before the first worker |
| `references/mechanics.md` | The run folder, every config key, what a tick does, every command |
| `references/workers.md` | How a worker starts, its brief, how to message it |
| `references/events.md` | Running on events instead of timers (`events: true`) |
| `references/harnesses.md` | What differs between Copilot CLI, Claude Code and Codex CLI |
| `references/shared-resources.md` | Ports, heavy runs, memory, budgets |
| `references/tick.md` | How to act on each line a tick prints |
| `references/multiplexers.md` | Choosing and probing the multiplexer, the adapter contract, Linux and WSL |
| `scripts/orch.py` | The mechanics: queue, workspaces, health, reviews, merges, budgets |
| `scripts/orch_hook.py` | The hook orchestrated sessions run, to report events |
| `scripts/mux.py` | The cmux, tmux, herdr and Rex adapters, their safety guards, and the live probe |
| `scripts/platform_probe.py` | Processes, load, memory and lock commands on macOS and Linux |
| `scripts/dashboard.py` | The run dashboard's server, on 127.0.0.1 only, behind a per-run secret path |
| `assets/dashboard/` | The dashboard page, prebuilt from [`dashboard/`](../../dashboard/), so an install needs no Node |
| `assets/mux_template.py` | The skeleton for an adapter to a multiplexer with none |
| `assets/config.example.json` | A starting config |
| `assets/config.jira-bitbucket.example.json` | A starting config for Jira issues and Bitbucket PRs |
| `agents/openai.yaml` | Tells Codex to run the skill only when you name it |
| `LICENSE.txt` | The MIT license; it travels with every install |

## Eval status

Graded on 2027-01-02, with three trials per task. All nine trials passed under
Copilot CLI (`msc`) after the Manager was added, and all nine under Claude Code
(`cld`) again after Codex workers were added.
The results are in
[`evals/cng-orchestrate/results/`](../../evals/cng-orchestrate/results/). Three
trials are a smoke check, not a pass rate.

The suite in [`evals/cng-orchestrate/`](../../evals/cng-orchestrate/)
covers preflight only. It checks that the orchestrator asks for missing parents
and an epic, that its one waiting message also asks for a spend budget, for
the follow-up scope and whether to start the Manager, and that it stops
instead of starting workers when no multiplexer answers or the companion
skills are missing.

The orchestration loop, the adapters and the dashboard are covered by 679 unit tests in
[`tests/orchestrator/`](../../tests/orchestrator/):

- one contract suite runs against every adapter;
- a live probe against a real tmux runs in CI on Linux;
- live herdr, cmux and Rex probes run on request.

A full run needs a disposable repository and remains a manual pilot.

## Known limits

- **No native Windows.** On Windows, run it inside WSL. Windows Terminal can't
  read a pane's screen back, so it can't be a multiplexer here.
- **Adapters for other multiplexers are per run.** One the orchestrator writes
  lives in that run's folder and isn't reused by the next run.
- **Not piloted on WSL.** WSL runs the same Linux code that CI tests.
- **Codex runs are new.** One live worker has been tested, not a full run.
  Codex CLI has no recurring prompts, so a Codex run needs `events: true` and the
  scripted merge, has no Manager, and can't host the orchestrator itself.
- **Five-hour usage limit:** Claude Code's limit, or a ChatGPT plan's under
  Codex, can pause a long run. The
  `events: true` mode exists to keep each session's context small.
- **Seven-day schedules:** a Claude Code recurring task deletes itself after
  seven days, so recreate the tick's schedule before then.
- **The dashboard only reads.** Every action stays with the orchestrator. The
  dashboard shows what the loop last wrote, so it lags the run by up to one
  round. Its PR stages come from the loop's own records, not a fresh read of
  the forge. Without `events: true` it runs only on demand.
- **Merging without CI trusts this machine.** The local run uses your
  operating system, tool versions and `copy_files`, not CI's runner, services
  or secrets. It can't stand in for checks that need those. If `main` runs no
  CI of its own, a break after these merges shows only in the full run on
  `main` before the run ends.
- **Files you mark as untested are your call.** A PR that changes only files
  under `merge.no_test_paths` runs no command. If a test does read one of them,
  the run won't notice until the full run on `main`.
- **A fixed finding has to say so right after its marker.** The merge reads
  every `(blocking)` as open unless the same line, or the next table cell, says
  it's fixed or resolved straight after it. Looser wording holds the merge
  until a review says it plainly.
- **The loop runs the code it started with.** When the skill changes on disk
  during a run, the loop says so once and keeps going; restart it to use the
  new code.
- **The Manager relays; it doesn't decide.** An answer you give it reaches the
  orchestrator marked as relayed. The orchestrator acts on it only where it
  could have chosen anyway, and asks you again in its own session for anything
  that opens a gate. Under Copilot CLI, a command outside the Manager's own
  waits for an approval nobody gives; the health check names the stuck dialog.
- **Other people's text reaches the agents, as data.** Workers and reviews read
  issues, PRs and comments. Only accounts that can push wake a worker, hold a
  merge or put an issue into the queue. An issue that someone who can't push
  filed under your parents is held until the orchestrator reads it. Anything
  else goes to the orchestrator as data, never to a worker. The text itself still
  reaches the models, which is why a public repository needs your yes
  (`allow_public_repo`).
- **Progress is checked once per full tick.** A stall shows up within a tick of its
  threshold, and `loop status` says `WATCH_STALE` when no full tick ran, as under
  a low GitHub rate limit.
- **A budget pause stops new work, not running work.** Sessions already running
  finish their step, and the spend is read once a tick, so a run can pass a
  checkpoint by what those sessions spend meanwhile. Under Claude Code or Codex, a dollar
  budget needs a price per model (`usage.usd_per_mtok`).
- **A follow-up's class is its filer's judgment.** The tick records it, and the
  round, when it first sees the issue, and flags a retitle, but it can't check
  that a `blocks-goal` follow-up really blocks the goal. On Jira, which records no
  reporter in the snapshot, it can't tell who filed a classed issue either.
- **Jira is read from a snapshot.** Scripts never call Jira. The orchestrator
  imports a search before each tick, so the tick sees Jira as of that import, and
  a stale snapshot starts no worker.
- **Bitbucket's merge call takes no expected head.** The merge step reads the
  head right before and right after the call, and takes the PR out of the queue
  if it moved. A push in the seconds between the last read and the call can still
  queue an unreviewed head; the queue's own build still runs CI on it.
- **Jira blockers can't be removed by hand.** `unblock --after` can't drop a
  `Blocks` link, because the snapshot adds it back. Use `unblock --early`.
- **Jira and Bitbucket have their own limits.** Some credentials can't add a PR
  to the merge queue through the API, so a person presses the button; the queue
  builds one PR at a time; and the Atlassian MCP server can't delete an issue.
  `references/mechanics.md`, "Jira and Bitbucket facts", lists them all.
