# The script, its run folder and its config

What `scripts/orch.py` does on each tick, the run folder it keeps, every config key, and every command.

Paths are relative to the `cng-orchestrate` skill folder.

## Keep the mechanics in a script

The tick has to do the same thing every time, so a script does the reconciling
and the agent acts only on the lines that need judgment. The script is
`scripts/orch.py` in this skill's folder. It reads everything
repository-specific from `config.json` in the run folder; start from
`assets/config.example.json`. Pass the
run folder to every command with `--dir`, or set `ORCH_DIR`. Write
`config.json` and the run's other files with your file-writing tool, not a
shell heredoc: Copilot CLI blocks a heredoc that expands a variable, such as
`$PWD`.

Run the installed skill's copy, and change it through pull requests to the
skill's repository. One run edited a copy in its run folder and grew seven helper
scripts beside it; at the end, the shared copy lacked most of what the run had
learned. If a fix can't wait for a PR, copy the whole skill folder into the run
folder, so the script keeps `references/tick.md`, `scripts/orch_hook.py` and the
sibling skills beside it, run that copy, and open the PR before the run ends.

Keep the run's folder in the orchestrator's session folder, never in a checkout.
Under Claude Code, which gives a session no folder, make one such as
`~/.claude/orch/<epic>-<date>/`:

```text
<session>/files/orch/
├── config.json         # repo, parents, epic, caps, rules, and the items
├── policy.md           # the user's rules for this run, quoted and dated (see SKILL.md, "Run the loop")
├── state.json          # written by the script: each item's status, workspace, session
├── decisions.json      # the current decision index and the earlier ones
├── decisions.md        # the decision log, when `decisions.file` points here
├── human.json          # the human checklist issue
├── revisions.json      # each checklist file item's revision, raised by `human --amend` and `human --done`
├── gates.json          # the PRs that wait on a checklist file item (`human --gate-pr`), until `human --done`
├── notify/             # with `notify`: outbox.jsonl, the messages and whether each was sent; replies/<id>.txt,
│                       # each reply from `notify.reply_from`; seen.json, the reply ids read so far (all owner-only)
├── roles/<role>.json   # the Reviewer, Merger and Manager sessions, with their prompts
├── bin/manager         # with a Manager: its one command, which runs only its four orch.py subcommands
├── owner/              # the owner's questions (`ask-owner`): questions.json, Q-<n>.md, answers/Q-<n>.md
├── manager/sent.json   # what the Manager re-delivered, and when (one per 30 minutes per thing)
├── roles/jobs/         # with `events`: each review job's brief and result
├── prompts/<n>.md      # each worker's brief
├── tasks/<n>.md        # a test-only item's task, copied by `queue --kind test`
├── rules.md            # with `worker_rules_file`: the worker rules, which each tick writes from `worker_rules`
├── docs-notes/<n>.md   # with `docs_owner`: what each other item says should change in the docs
├── backlog/<n>.md      # follow-ups beyond the goal, one line each, from worker n (`pr-<n>.md`: a review job;
│                       # `verify.md`: the merge step's flaky checks)
├── backlog.md, backlog.json  # the backlog the tick collects from them; its issue, digests and dropped lines
├── test-timing.json    # `time-tests`: one measured test run and the counts it suggests
├── launch/<target>.sh  # the last command that started each session; `orch.py` types `sh <file>`
├── prompts/<n>-loop.md # with `events`: the review-loop brief a fresh session starts from
├── questions/<n>.md    # written by a worker: HUMAN items, hard-limit conflicts
├── answers/<n>.md      # written by the orchestrator
├── status/<n>.json     # one line from the worker: phase, PR, other PRs, note, and what it waits on (`waiting`), if anything
├── events/<target>.ndjson  # written by the hooks: session starts, turns, refusals, opened PRs
├── threads/<session>   # under Codex: the thread ids it gave that session, oldest first
├── wakes/<n>.md        # the links behind each PR wake
├── http-cache/         # stored GitHub replies and their ETags
├── finished-prs.json   # PRs that merged or closed, which the passes over every run PR skip
├── loop.json, wake-state.json  # the loop's process, the orchestrator's workspace, what woke it
├── trust-keys.json     # the trust keys as `orch.py set` last wrote them
├── rex-session.json   # under Rex: the run's session, by id, whatever an agent renamed it to
├── health-state.json, denials-state.json  # nudges and restarts; how far each Claude Code log was read for denials
├── verify/             # with allow_merge_without_ci: each local verification's log and result
├── dashboard/          # snapshot.json (each round), history.ndjson, server.json with the address (all 0600)
└── logs/               # orch.log; tick-latest.txt, local-latest.txt, ticks.log; with the loop, wake-latest.txt
```

The top of `config.json` names the run: `repo`, `main_checkout`,
`worktree_root`, `branch_prefix`, `parents`, and `epic` are required. The
optional keys:

| Key | What it does |
|---|---|
| `epic_via` | issues between a parent and the epic |
| `gh_user` | the `gh` account every command uses, and whose reviews count |
| `max_active`, `lane_caps` | the cap, and the cap per lane |
| `park_in_merge_queue`, `park_idle_minutes` | close the session of a worker whose PR waits in the merge queue, at a head the tick's merge step saw on its branch, and that has been idle this long (15), so its slot goes to the next ticket on the next tick; its worktree stays, and it restarts first if the PR leaves the queue without merging. Bitbucket merge queue only |
| `stale_minutes` | silence before the tick types a check-in (45) |
| `phase_minutes` | how many active minutes a phase may take before the tick reports `SLOW`. Minutes the worker waits don't count: its PR in the merge queue, a review job on its head, CI still running at its head, a question without an answer, a hold or a park, or a `waiting` note in its status file |
| `copy_files` | files copied from the main checkout into each worktree (none by default; list `.env` here only if workers need it, knowing every worker then holds its secrets). Each copy keeps its source's mode for the owner and none for anyone else, so a `0600` file stays `0600` and a `0644` one becomes `0600`. Only the user's answer to `references/preflight.md` step 10 sets it |
| `port_lock`, `port_lock_covers` | one shared lock for fixed ports |
| `port_blocks`, `port_block_rule` | a port block per worker, and the brief line for it (`{b}`) |
| `heavy_slots`, `heavy_slot_rule` | heavy-run lock files, and the brief line for them (`{file}`) |
| `bootstrap`, `worker_rules`, `hard_limits` | lines in each worker's brief |
| `worker_rules_file` | `true` puts `worker_rules` in `rules.md` in the run folder instead of in each brief. Each brief names the file and its SHA-256, and says to read it before starting and after every compaction. Each tick writes the file from `worker_rules` again, and says `ATTENTION rules` when someone else changed it. Off by default |
| `docs_owner`, `docs_paths` | the item that owns the documentation, and the globs of that documentation. Every other worker's brief says not to edit those paths and to write what should change in `docs-notes/<its item>.md`; each review job's brief says the same for a documentation finding. The owner waits on every other item but test-only ones, and its brief lists the notes, which are data. Once it reports `done`, the tick names each note its status `notes` list leaves out (`ATTENTION docs`). Off by default |
| `followups` | how follow-ups become work. Every worker's and review job's brief says to sort each one as `blocks-goal`, `improves-product` or `tooling-nit`, to file one of a class in `queue` (`["blocks-goal"]`; preflight step 10 asks) with its class and ticket first in the title (`[blocks-goal from #12] ...`), and to write each other one as a line in `backlog/`. `rounds` (2): how many rounds of follow-ups the run takes; a worker in the last round files none. `backlog_issue`: whether the backlog is also an issue (by default yes, unless the repository is public). `max` and `kinds` cap the issues per ticket; the rest go to `overflow_parent` as one list item each, or to the backlog |
| `harness` | `copilot` (the default), `claude` or `codex`: the CLI every worker and role runs in. `codex` needs what `references/harnesses.md` lists |
| `multiplexer` | `cmux` (the default), `tmux`, `herdr`, `rex`, or an approved adapter file in the run folder such as `mux/zellij.py`: where every session runs (`references/multiplexers.md`) |
| `multiplexer_sha256` | the SHA-256 of an adapter file, written only after the user approves it in `references/preflight.md` step 10; a file that no longer matches fails with `MUX_NOT_APPROVED` |
| `tmux_session`, `tmux_socket` | the tmux session for the run's windows (`cng-<epic>`), and a separate tmux server (`tmux -L`) |
| `herdr_session` | a herdr session other than the default |
| `rex_session` | the label of the Rex session that holds the run's tabs (`cng-<epic>`) |
| `allow_unattended_workers` | must be `true` before any worker, Reviewer, Merger or review job starts: they run without permission prompts, in the repository's worktrees, with the run's `gh` login. Until then every start fails with `UNATTENDED_NOT_ALLOWED`. Only the user's yes to `references/preflight.md` step 10 sets it |
| `skills` | the absolute path of a companion skill's `SKILL.md`, by name, such as `{"cng-plan": "/path/to/cng-plan/SKILL.md"}`; overrides the search beside this skill, then in `~/.claude/skills`, `~/.agents/skills`, `~/.copilot/skills` and the main checkout's skill folders. A missing companion skill fails every start with `MISSING_SKILLS` |
| `allow_public_repo` | `true` to run on a public repository, where anyone can comment on the run's PRs and issues and the sessions read those comments. Until then every start fails with `PUBLIC_REPO`; a visibility that can't be read counts as public. Only the user's yes to `references/preflight.md` step 10 sets it |
| `allow_unchecked_removals` | Claude Code in `bypassPermissions` mode only: `true` starts every session with `CLAUDE_CODE_EVEN_MORE_DANGEROUSLY_SKIP_PERMISSIONS=1`, so Claude Code's removal check runs every delete, and every command it can't parse, without asking a person. Otherwise the check denies those after a two-minute prompt and the tick reports `SAFETY_DENIED`. Off by default. A `PermissionRequest` hook in the repository's `.claude/settings.json` keeps the variable from taking effect. Only the user's answer to `references/preflight.md` step 10 sets it |
| `allow_merge_without_ci` | with the scripted merge only: `true` merges a PR on the merge step's own run of `merge.verify_commands` and its review job, not on CI. Once the PR's worker is past `implementing` and, by default, its review passed (`merge.verify_after_review`), the merge step starts `orch.py verify-run`. It merges the head into `main` in a fresh, detached worktree under `worktree_root` that is never pushed, copies `copy_files` into it, and, when a command runs, takes one of `merge.verify_slots` (its `verify_minutes` start then), a heavy-run slot and the port lock. It runs the commands in order, posts the outcome as the commit status `merge.verify_status` on the head (fixed text, never a local path or a command), writes `verify/pr-<n>-<head>-<job>.json`, and removes the worktree. A failed command goes to the worker with its log (`VERIFY_FAILED`). A run that couldn't answer is `VERIFY_STUCK`. When `main` changes a file the PR changes after the run, the run repeats on the new `main` (`VERIFY_AGAIN`). These still take CI: a CI-lane PR, a PR that changes a file under `merge.ci_paths`, and every PR while `main`'s own CI is red (`MAIN_RED`, until `MAIN_GREEN`). That's judged by the newest of `main`'s last 20 commits whose `merge.main_check` finished; a cancelled run counts for nothing. While it can't be read, nothing merges without CI. A blocked Actions budget stops only CI. Off by default. Only the user's answer to `references/preflight.md` step 10 sets it |
| `worker_model`, `worker_reasoning_effort` | on every worker's command (`claude-opus-5.5` in Copilot, `claude-opus-5-5` in Claude Code, `gpt-6.3-astra` in Codex; `xhigh`); set the effort to `null` for a model that refuses the flag |
| `role_model`, `role_reasoning_effort` | the same for the Reviewers and Merger; default to the worker's |
| `worker_task_wait_seconds` | Copilot only: how long autopilot waits on a background task (3600) |
| `worker_env` | extra environment on every worker's and role's command, for example `["NODE_OPTIONS=--max-old-space-size=6144"]` for Copilot |
| `copilot_command` | Copilot only: the program each worker and role starts with, in place of `copilot`, for example a script in the run folder that signs the session in as the run's account and runs `copilot` with the same arguments. Liveness still finds the session by its `--session-id` |
| `worker_permission_mode`, `role_permission_mode` | Claude Code only: `--permission-mode` for the workers and the roles (`bypassPermissions`, as Copilot's `--allow-all`; or `auto`) |
| `claude_disallowed_tools` | Claude Code only: tools no worker or role may call, because each waits for a person (`AskUserQuestion`, `EnterPlanMode`, `ExitPlanMode`) |
| `claude_projects_dir` | Claude Code only: where the session logs are (`~/.claude/projects`, or `$CLAUDE_CONFIG_DIR/projects`) |
| `screen_markers` | Claude Code and Codex: the regular expressions `session` and `busy`, and the `lines` to read, that tell the health check what a workspace's screen shows |
| `usage` | Claude Code and Codex: `usd_per_mtok`, the dollars per million `input`, `output`, `cache_write`, and `cache_read` tokens for each model. Without it, the spend shows tokens alone |
| `snapshot_root` | Claude Code and Codex: where the roles make their source snapshots (`<run folder>/snapshots`) |
| `decisions` | the decision index: `index`, `title_prefix`, `labels`, `instruction`, `project`; or a markdown log instead: `file`, `heading`, `instruction`. Each log entry names its tickets, who decided, when (from the clock), and its theme, if any |
| `board` | the board whose cards follow the work: `owner`, `number`, `id`, `status_field`, and `options` (`in_progress`, `in_review`, `done` option ids) |
| `human_checklist` | the checklist issue's `title` and `labels` |
| `reviewers` | `thresholds` for starting Reviewer B and C (3 and 6 waiting PRs), `auto_start`, and `assign` (`false` when the Reviewers pick their own PRs, for example by author with a claim; the tick then only reports `WAITING_REVIEW`), and `rounds` (2): from that many full reviews of one PR, its review job's brief says only what stops the goal, a leaked secret or a stranger getting in blocks it |
| `health` | `worker_minutes` (20) and `role_minutes` (15) idle before a nudge, `nudge_gap_minutes` (20) |
| `goals` | URLs that must answer: `name`, `url`, `ok` (status codes) |
| `actions_budget` | `org` and `near_dollars` for the Actions budget check |
| `credits` | `budget` in AI credits (`CREDITS_NEAR_LIMIT` at 90%), and `usd_per_credit` (0.01) |
| `budget` | `usd`, the run's spend budget in US dollars (preflight step 10 asks), `checkpoints` in percent (`[50, 80, 100]`), and `grace_minutes` (30) a worker gets to stop at a safe point once the budget is spent. Under Claude Code the dollars need `usage.usd_per_mtok`. Change it only with `set` or `budget-ok --usd` |
| `disk` | `path` and `low_gb` (20) |
| `ci_label`, `orchestrator_merge_label`, `aggregate_jobs` | `check`, `orchestrator-merge`, and the jobs that only summarize others (`CI gate`) |
| `events` | `true` drives the run by the loop, the hooks, and wakes instead of schedules (see `references/events.md`) |
| `pr_wake`, `fresh_on_review_loop` | with `events`: wake workers on PR changes, and start the review loop in a fresh session (both `true`) |
| `worker_compact_at` | a fraction of the context window, such as `0.25`, at which a worker's session compacts; refused under Codex |
| `hooks` | the hook environment on launches: on with `events`, off without; set it to override |
| `reviewers.rules` | lines added to every review job's brief, as `worker_rules` are to a worker's, for example a cap on follow-ups |
| `manager` | `enabled` (`false`): the user's answer to preflight step 10's tenth question; `minutes` (10, from 5 to 30), how often the Manager checks |
| `notify.command` | an argv list, such as `["/path/to/send-to-me", "--channel", "run"]`, that sends the user a message: `orch.py notify` runs it without a shell, with the message on standard input and its id in `ORCH_NOTIFY_ID`, for at most 30 seconds. Delivery is at least once (a crash right after a send repeats it), so the program should drop an id it has seen. Name a program of its own, not a shell or a tool such as `curl`: the hook refuses it in every session the run starts. Off by default |
| `notify.replies_command`, `notify.reply_from` | an argv list that prints the user's replies as JSON lines `{"id", "text", "from"}`, and the account the user's own replies come from. Each tick runs it; only a reply whose `from` is `notify.reply_from` counts, once per id. The hook refuses its program too. Off by default |
| `reviewers.mode`, `reviewers.job_minutes`, `reviewers.idle_minutes`, `reviewers.result_grace_seconds`, `reviewers.start_grace_seconds`, `reviewers.followup_effort` | with `events`: `jobs` (the default) or `session`; how long a review job may run before `SLOW` (120); how long one may sit idle with no result before it's stopped (10), counting its background agents' work as activity; how long a session that wrote its result may take to end its turn before the slot frees anyway (20); how long a new job's process has to show before it counts as stopped (180); the effort for a follow-up review job (the role's own) |
| `merge` | `enabled` (`false`), `ci_slots` (1), `ci_minutes` before `CI_STUCK` (90), `stall_minutes` before `MERGE_STALLED` (60); needs `events`, review jobs, and `gh_user`. With `allow_merge_without_ci`: `verify_commands` (the shell commands, in order, from the user's answer; the first is usually the install step), `verify_slots`, how many runs' commands go at once (1, or the user's answer; `verify-run` holds one, and the merge step starts up to 4 jobs more, which wait for one, so a change that runs nothing never queues), `verify_minutes` for one whole run, lock waits included (60), `ci_paths` (`.github/workflows/*`, `.github/actions/*`), `verify_status` (`local verification`), and `main_check`, the check that reports on `main` (`CI gate`). Sized to the change: `verify_setup`, commands such as the install step, run first and only when a command runs; a `verify_commands` entry may be `{"run": <command>, "paths": [<glob>, ...]}`, which runs only when the change touches one of those paths (`*` stays in one path segment, `**` spans any, and a glob without `/` matches a name at any depth); `text_files` (`.md`, `.rst`, `.adoc`, `LICENSE`, `LICENSE.md`, `LICENSE.txt`), the names a change may touch and run no command; `retry_failed` (1), a failed command rerun once on the same clean tree; `failed_minutes` (15) a failed merge run (local verification or CI) waits with no push and no retry before `VERIFY_WAITING` or `CI_WAITING`; `no_test_paths` (`[]`), path globs of files no test reads, such as `prototype/**`: a regular file under one counts as text, unless a scoped command covers it, and the commit status and `VERIFY_PASSED` name the rule; `verify_inputs`, globs of the files the verification itself runs (by default the repository files its setup and command words name, such as `scripts/check.sh`): a PR that changes one runs every command and the full verification's, and its merge says `ATTENTION merge: #<pr> changed <file>`; `full_verify_commands` (every verification command), what the full verification of `main` runs; `verify_after_review` (`true`): the verification starts only once the merge's review gate passes (no open re-review request, the review job's verdict at the head, no blocking thread, no later objection), so a head the review sends back is never verified; `"all-threads"` also waits, before the run and again before the merge, for every unresolved thread that an account with write access started; `false` starts it once the worker is done |
| `loop` | `tick_minutes` (10), `min_gap_seconds` between local rounds (90), `repeat_minutes` before the same wake again (120), `quiet_minutes` (30) of no progress before `NO_PROGRESS`, `chain_minutes` (10) before a wait that holds other items is `BLOCKED_CHAIN`, `rate_floor` REST requests below which the GitHub sweep waits (500), `fail_wake` failed rounds before `LOOP_FAILING` (3) |
| `machine` | `load_max` (30), `min_free_pct` (10), `hot_minutes` (20); `enabled: false` turns the cap changes off |
| `model_check` | `false` stops restarting workers that answer on another model |
| `dashboard` | `serve`: `"loop"`, where the loop serves the run dashboard for the whole run (with `events`), or `"on-demand"` (the default), where nothing listens until the user runs the command `progress` prints. Preflight step 10 asks which. `port` (`0`): the port, where `0` takes any free one. `configure` refuses any other value, and `set` won't write one. The loop follows a change to `serve` after its next round |

Without `worker_model` and `worker_reasoning_effort`, Copilot's managed
organization settings switch a new session to their default model a second after
it starts, and Claude Code starts Opus 5.5 at `medium` effort. Without
`worker_task_wait_seconds`, Copilot's autopilot ends a worker's turn after 10
minutes of waiting on a background task, and the worker sits idle at its prompt
until something types into it. Claude Code needs no such setting: a background
task that ends wakes its session.

Git checks each worktree out with umask `022`, whatever the user's own, so a
tool that reads the checkout as another user, such as an image build, can read
its tracked files; the run's own umask is back right after.

Workers keep their branches on top of `main` by rebasing and pushing with
`--force-with-lease`. No process merges `main` into a branch, and the Merger
never updates a branch; it asks the author to rebase.

Each item in `config.json` takes `n`, `lane`, `parent`, and either a `slug` or an
existing `branch` and `worktree`. Optional fields: `after`, `early_start`,
`decision`, `extra` (context such as earlier work), `note` (one line from the
orchestrator), `skip_plan`, `light_plan`, and `kind: "pr"` for an open PR that
closes no issue. `queue` adds items to `state.json` the same way, and `queue
--kind test` adds a test-only item: a worker in its own worktree whose brief's
task is the file you give, with no PR, branch push or review, which closes once
its status says `done`. `edit` keeps its changes in `state.json` as overrides,
applied whenever the items load; `config.json` stays as you wrote it.

Each `tick`:

1. Reads the parents' sub-issue trees over REST, at every depth. Every session
   can share one account, and GraphQL reads compete with the workers for its
   budget. Reports an open sub-issue missing from the config as `NEW`, then as
   `TRIAGE` on every tick until it's queued or held. A follow-up records its
   class and round once, here: one of a class `followups.queue` takes, within
   `followups.rounds`, is `NEW` with its class and round; any other goes to the
   backlog (`BACKLOG`, a status outside the run's stories that counts as settled),
   and one that may block the goal past the round cap also raises `ATTENTION`. A
   classed issue another account filed is held with `ATTENTION`, and so is any issue
   filed by an account that can't push (read once per account from the
   collaborator permission API; Jira issues aren't checked). A later change
   to an item's class raises `ATTENTION` and changes nothing. A decision index,
   the human checklist or the backlog issue is held at once, with a `HELD` line. Their own sub-issues
   are the owner's records, and the tick skips them, but it reads below each
   record: a PR that carries out a decision has the decision as its ticket,
   and its review files follow-ups there.
2. Retries removing the worktree of each finished worker whose worktree a
   running process kept, and reports `REMOVED` when it goes.
3. For each active worker:
   - A test-only item whose status says `done`: closes it the same way, whatever its
     ticket says. Review jobs, the merge step and the search for a ticket's other PRs
     skip it, and a PR its status names isn't recorded.
   - Ticket closed, or the PR merged for a `pr` item: closes the workspace (in cmux with
     `--force`, which a workspace with a running process needs) and marks it
     done. A ticket whose worker lists another PR in its status `prs` that is still
     open keeps its worker, reported once as `KEPT`, until that PR merges or closes:
     a review fix that missed its PR's merge goes out as a follow-up PR, and that
     PR's review needs its author. With `tracker: jira`, the ticket's own open PR,
     and an open PR the tick found on another of its branches, keep it too: any
     session can move a Jira issue to Done. If the
     close fails and the workspace is still open, the worker stays active with
     its slot and worktree, the tick reports `ATTENTION`, and the next tick
     tries the close again. After a successful close, it removes the worker's
     worktree with `git worktree remove`, which keeps the branch. It removes it
     only when HEAD is on a branch, nothing is changed or untracked (whatever
     `status.showUntrackedFiles` says), no commit is missing from the upstream,
     and a complete process scan (`lsof` exiting 0 on macOS, `/proc` on Linux)
     finds no process running in it.
     Otherwise it keeps the worktree, and the `CLOSED` line says why.
   - PR merged with the ticket open, or PR closed unmerged: reports `ATTENTION`.
   - A question with no newer answer: reports `QUESTION`; one whose first line
     starts `RERUN:` reports `RERUN_REQUEST`, with the build `merge-queue.json`
     records for the PR, never a link from the question.
   - Workspace or process gone: restarts it in the same session (`--session-id`
     in Copilot, `--resume` in Claude Code), up to three times, then reports
     `ATTENTION`.
   - Event log silent longer than `stale_minutes` and not waiting for the user:
     types a check-in, up to four times, then reports `ATTENTION`.
   - Records every PR the worker lists in its status `prs`, beside its ticket's
     PR, so each one reaches the Reviewers and the rebase check. With
     `tracker: jira`, the PRs the tick found on the ticket's branches stay there
     whatever the status lists.
   - Takes one sample: is the worker working, or waiting, and on what. The
     minutes since the last tick count toward its phase only when the last
     sample was work, so a wait that ends just before a tick counts nothing.
   - Working longer in one phase than `phase_minutes` allows: reports `SLOW`, at
     most once an hour. Waiting past it: no `SLOW`; its `SUMMARY` line shows
     `waiting=<what>` instead (`merge-queue`, `review`, `ci`, `question`, or the
     worker's own `waiting` note, cut at 80 characters).
   - With a session switch deferred for the heavy-run slot: makes the switch
     once no process in the worktree has the slot's lock file open.
   - Shows the worker's phase on its workspace: the cmux sidebar, the tmux pane
     option `@cng_status`, or the herdr or Rex pane label.
4. Before anything else in the tick, even the tracker read, it reads the spend against
   `budget.usd` (a local round does too), and saves what it found. At
   each checkpoint not yet passed the run pauses: `BUDGET_PAUSE`, on every tick
   until `orch.py budget-ok`, with the spend, the estimated cost to finish and
   the total. While paused no queued or released item starts, no review job or
   Reviewer starts, and the waiting counts as waiting, not as slow work; a parked
   worker whose PR came back still resumes, and merges go on. Once the budget is
   spent, each running worker is told to stop at a safe point and is stopped
   `budget.grace_minutes` later (`BUDGET_STOPPING`, `BUDGET_STOPPED`); the
   health check doesn't restart it until the go-ahead (`BUDGET_HELD`). The
   spend never counts below its highest reading. A budget or price key changed
   outside `orch.py set` holds the pause too, and so does a spend it can't read or
   price. A budget changed with `set` never lifts a pause, only `budget-ok` does;
   a raise counts the checkpoints below it as passed, and a lower budget keeps a
   spent one paused. No session switch or model restart brings back a worker
   the budget stopped.
   Then it marks an item folded into another (`fold`) complete once that one is, and
   asks for its ticket's close: with `tracker: jira` a `JIRA_TRANSITION` line
   until the snapshot shows it Done, on GitHub an `ATTENTION` line until it
   closes; either keeps the run from `ALL_DONE`. Then it starts queued items
   while slots are free, inside the lane caps, once their
   `after` issues have closed (or at once, with `early_start`), with a heavy-run
   slot and a port block when the run has them. Holds an item instead if another
   open PR already closes its issue (`closingIssuesReferences`). A held worker
   holds no slot. A worker `release` put back in the queue comes first: it
   carries on in its own workspace when that is still open, or in a new one, with
   its own session and a message (`RESUMED`), never as a second worker.
5. Asks a worker to rebase when its PR conflicts with `main`, or is behind `main`
   while it carries `check` or `orchestrator-merge` (`REBASE`).
6. Checks each goal URL (`GOAL_OK`, `GOAL_FAIL`).
7. Reports a CI job that failed on two or more open PRs with `check` within a
   day (`SHARED_FAILURE`), once per job and set of PRs.
8. When the config names a `board`, moves the run's cards (`BOARD`): an issue is
   "In progress" while its worker works, "In review" once its own PR is open,
   and "Done" once it closes; each run PR is on the board too, "In review"
   while open and "Done" once merged. A PR closed without merging keeps its
   card where it is. The tick writes only when the column it wants changes, so
   a card a person moves stays put until the work moves on. It keeps each
   card's id, so a move after the first is one write. A PR or issue it can't
   read, or a card it can't write, shows on its own `ATTENTION board` line and
   retries on the next tick, while the other cards move. A closed PR is read
   again while its worker works, in case it reopens. A `board` block missing a
   key moves nothing and names the key.
9. Unless `--no-roles`:
   - Finds stopped or stalled workers and roles (`STOPPED`, `STALLED`). A stopped
     role restarts with its session, at most three times, and only when its
     screen shows no Copilot. A stalled session gets one nudge per gap; a worker
     that is done, waiting on the user, or was just restarted or nudged is left
     alone.
   - Deals the PRs waiting for a full review across the Reviewers (`WAITING_REVIEW`,
     `ASSIGNED`), starting Reviewer B and C at the thresholds (`STARTED`). A PR
     keeps the Reviewer it was given; new ones go to the least-loaded Reviewer.
     The waiting PRs are the workers' PRs, the still-open PRs of finished or held
     items, and any PR sent with `orch.py review`.
   - Collects the backlog (`BACKLOG_UPDATED`): the lines sessions wrote in `backlog/`, and every item with the
     backlog status, into `backlog.md`, and into one issue of the run's own, under no parent, when
     `followups.backlog_issue` allows. Only regular files with an item's name are read, never through a link; each
     line is cut short, with local paths redacted, and shown as code, so a mention, a reference or a link in it
     stays text. A line that looks like a secret is left out for good (`ATTENTION backlog`). With Jira,
     `JIRA_SYNC` asks you to mirror the file.
   - Reads the Actions spend, the AI credits (under Claude Code, the tokens) the run's sessions used, and free
     disk (`BUDGET`, `ACTIONS_NEAR_LIMIT`, `ACTIONS_BLOCKED`, `CREDITS_NEAR_LIMIT`,
     `DISK_LOW`, `DISK_DROP`). Each part runs on its own, so a billing API refusal
     doesn't hide the others. A job GitHub refused to start for billing is
     `ACTIONS_BLOCKED` too, without `actions_budget`: no new CI starts for an hour,
     or until a CI run starts after it. When Actions comes back after a block, it tells the
     workers and the Merger once.
10. Prints `SUMMARY`, one line per active worker, the event lines, and `ALL_DONE`
   when nothing is left (after a merge that ran fewer than every verification
   command, once every command passed on `main`'s tip: `FULL_VERIFY_START`,
   `FULL_VERIFY_PASSED`, `FULL_VERIFY_FAILED`; it waits while a verification key
   differs from its record, and a run past `merge.verify_minutes` is stopped and
   started again. `ONLY_HELD` waits for it too), or `ONLY_HELD` when only held items remain. With
   `ONLY_HELD`, no PR on its way through the merge queue, no review job running,
   no Jira move or `JIRA_TODO` line owed, and no held item with an open PR, a
   third tick in a row whose lines are the same (the `SUMMARY`, `MACHINE` and
   `BUDGET` lines, times and minute counts aside) also prints `QUIET` once. With `events`, the loop
   then wakes nobody for `ONLY_HELD`; any other wake line ends the quiet.

A tick that finds another orch.py command running prints `BUSY` and stops.
Commands that change state or config wait up to five minutes for the lock, then
print `BUSY` and exit 1. `decide`, `human` and `notify` take their own lock, so a
worker records a decision during a tick; `human --gate-pr` and `human --done` wait
for the run lock as well, so a gate never lands between the merge step's read of
the gates and its queue add. The tick saves its state right after starting
workers and again at the end, so a tick killed during its slower checks never
starts the same item twice.

The trust keys decide who and what the run trusts: `allow_unattended_workers`,
`worker_rules`, `reviewers.rules`, `bitbucket.trusted_accounts`, `merge.enabled`,
`merge.title_prefix`, `merge.skip_prs`, `merge.flaky_signatures`, `notify.command`,
`notify.replies_command`, `notify.reply_from`, the budget and price keys (`budget`,
`credits.budget`, `credits.usd_per_credit`, `usage.usd_per_mtok`), the keys that
decide a PR's proof without CI (`allow_merge_without_ci`, `merge.verify_commands`,
`merge.verify_setup`, `merge.text_files`, `merge.retry_failed`, `merge.ci_paths`,
`merge.verify_after_review`, `merge.no_test_paths`, `merge.verify_inputs`,
`merge.full_verify_commands`),
and `followups.queue`, `followups.rounds` and `followups.backlog_issue`. While a
budget or price key differs from its record the run stays paused, and while a
verification key does every PR takes CI. `set` and `rule add` record what
they write in `trust-keys.json`. The first tick records them all, and a tick after
an upgrade records the keys the file lacks; each says so once in an
`ATTENTION config` line. A key that can only narrow a PR's proof
(`merge.no_test_paths`, `merge.verify_inputs`, `merge.full_verify_commands`) is
recorded unset, so a value written by hand before the upgrade is drift until
`set` writes it. Any other change, by hand or by a session, shows as
`ATTENTION config: <key> changed outside orch.py set` on every tick until it's
recorded.

Sessions the run starts with its hooks on (`events`, or `hooks`) carry
`ORCH_TARGET`: an item, or a Reviewer or Merger slot. Such a session may run only
the commands its brief names; `orch.py` exits with `REFUSED: <command> is the
orchestrator's` for any other. It also reads `ORCH_TARGET` from the environment of
every parent process (on Linux from `/proc`, on macOS with `ps -wwE`), so `env -i` or `env -u ORCH_TARGET` doesn't
hide a session: `bb-reply`, `bb-resolve` and `bb-review` check what each of those
sessions may post on, not only the command's own environment. The hook
refuses the same commands by subcommand, `env -i`, `env -` and
`env --ignore-environment`, and any command that names the session variables. In every session but a Reviewer
slot's, it also refuses editing, deleting or dismissing a review or a review comment (`gh pr comment --edit-last`
or `--delete-last`, a PATCH, PUT or DELETE on one, the GraphQL mutations that update, delete, dismiss or minimize
one) and resolving or unresolving a thread: a worker answers a finding with a reply and a push. Neither the orchestrator's own session nor the loop
carries `ORCH_TARGET`. Options are never abbreviated: `--decided` is no
`--decided-by`. Every session runs as the same user, so this stops a session's
direct commands, not a script it writes and runs.

| Session | Its `orch.py` commands |
|---|---|
| a worker | `decide` (with no `--decided-by`: the decision is recorded as by the worker for its item; and no `--minor`: a session's decisions reach Jira); with `forge: bitbucket` also `bb-reply` and `bb-ci` |
| a Bitbucket review job | a worker's, and `bb-review` and `bb-resolve` |
| a GitHub review job, a long-lived Reviewer, the Merger | none |
| the Manager | `manager-check`, `manager-tell`, `owner-questions` (not `--close`), `owner-answer`, and only through `<run folder>/bin/manager` |

The other commands:

| Command | Does |
|---|---|
| `status` | prints every item, with a queued PR's place in the merge queue |
| `skills` | prints where each companion skill's `SKILL.md` is, and exits 1 with the install command if one is missing; needs no `--dir` |
| `mux detect` | names the multiplexer a new run should use and why; needs no `--dir` |
| `mux check [--adapter <name or file>]` | the live probe: creates a target, runs a command in it, reads it back, closes it; prints an adapter file's SHA-256 for the user's approval |
| `mux list`, `mux read <id> [--lines N]` | the run's targets, and one target's screen, in any multiplexer. `<id>` may also be the workspace `mux list` shows a target in (its second column): one with a single pane reads that pane, one with several is refused with their ids |
| `mux cleanup` | at the end of the run: ends the run's own tmux or Rex session once no tab is left in it |
| `machine` | cores, memory, load, free memory, and free disk where the worktrees go, on macOS or Linux; needs no `--dir` |
| `answer <n> --file <f>` | saves an answer and tells worker `n` to read it |
| `queue <n> --lane <l> [--parent <p>] [--decision <text>] [--after <n>...] [--early] [--light-plan] [--note <text>] [--kind test --brief-file <f>]` | adds an item. With `tracker: jira` the parent defaults to the issue's parent in the snapshot. A held item stays held (`QUEUED <n> ... (still held: <why>)`) until `release`. `--light-plan` asks for a few lines of plan and one rubber-duck pass, `--note` puts one line in the brief, and `--kind test` makes a test-only item whose task is the file |
| `edit <n> [--light-plan/--no-light-plan] [--after <n>...] [--add-after <n>...] [--note <text>] [--lane <l>] [--early/--no-early]` | changes a tracked item: `--after` replaces what it waits on, `--add-after` adds to it, and an empty `--note` removes the note. It prints the item as it now loads, and rewrites an active worker's brief when the change moves it; tell the worker with `say`. With `tracker: jira`, a `Blocks` link still counts as a wait |
| `fold <n> --into <m>` | holds `n` as `folded into <m>`: `m` does its work. Once `m` is complete, `n` is too, and the tick asks for `n`'s close. Refused while `n` has a worker or an open PR, for `n` itself, and for a fold that makes a cycle. `hold` or `release` undoes a fold |
| `rereview <pr> --reason <text>`, `rereview <pr> --cancel` | asks for a new review of a run PR at its head, on new evidence: a new review job with its own job id (`<job>-rr<n>`), result file and marker, whose brief holds the reason (one line, at most 300 characters) as data, the earlier review of that head, and the order to check each earlier blocking finding again. The merge holds the PR (`MERGE_HOLD #<pr>: re-review requested`) until that job's own review checks out: on Bitbucket its record's summary comment stands as posted, on GitHub the review its result names is a full review submitted after the request. A result file alone closes nothing, and the line says so while the review doesn't check out. Once the request closes, no review older than it passes the Bitbucket merge gate. One open request per PR; refused for a PR that isn't the run's, and with `forge: bitbucket` for one on its way through the merge queue. A job that can't review the PR leaves the request open, dealt no more, until you ask again or `--cancel` it |
| `backlog [<n> --class <c> [--reason <text>]]` | moves an item to the owner's backlog (class `blocks-goal`, `improves-product`, `tooling-nit` or `unsorted`), and names every item that waited on it, whose wait is over; without `n`, says where the backlog is |
| `snooze <#pr \| run> --minutes <n> --reason <t>`, `snooze <subject> --off` | records a deliberate wait, for at most 24 hours: a PR's `MERGE_STALLED`, `VERIFY_WAITING`, `CI_WAITING` and `BLOCKED_CHAIN`, or the run's `NO_PROGRESS`, then only say it waits. It mutes no failure: the PR still waits for a push or a retry |
| `roles start manager` | with `manager.enabled`: writes the Manager's brief (`roles/manager-prompt.md`) and its one command (`bin/manager`), and starts it from the orchestrator's pane, which it records. It always carries the run's hook environment and `ORCH_TARGET=manager`, and the hook refuses every shell command but one plain call of `bin/manager`. Its harness allows the same: Claude Code runs it in `dontAsk` mode with only `bin/manager` and its schedule tools, reading the checkout's local settings only, not the user's saved approvals; Copilot runs it without `--allow-all` and with `COPILOT_ALLOW_ALL` cleared, so anything else waits for an approval nobody gives. It can't be adopted |
| `manager-check` | the Manager's: what waits, from files only. Prints the loop's state, the progress watch's findings, a wake or question nobody answered, a worker that wrote its status note and went quiet with no question (never the note's words), and the owner's questions. A line that is due ends with the exact `manager-tell` to run. `MANAGER_OK` when nothing waits, `RUN_DONE` once the tick said `ALL_DONE` |
| `manager-tell <orchestrator\|n> --code <STUCK\|UNANSWERED\|QUESTION\|ASKS\|LOOP\|OWNER> --about <#pr\|n\|Q-n\|run\|loop>` | the Manager's: re-delivers one thing, in orch.py's own words, at most once per 30 minutes. To the orchestrator (the pane the loop wakes, or without the loop the pane that started the Manager), it appends to `logs/manager-latest.txt` and types a short message; when the orchestrator's session isn't on its screen, it notifies the owner (`notify.command`) at once, at most once an hour. To a worker, it types a fixed sentence that names its question file |
| `ask-owner --title <t> --body-file <f>` | the orchestrator's: asks the owner something (`Q-<n>`). The Manager shows it, `progress` lists it under the table until it's answered, and `notify.command` sends its title |
| `owner-questions [--all] [--close Q-<n>]` | lists the open questions (or all); `--close` is the orchestrator's word that it read a relayed answer |
| `owner-answer Q-<n> (--text <t> \| --file <f>)` | records the owner's answer. From the orchestrator's own session it closes the question; from the Manager it's relayed, and `OWNER_ANSWER` wakes the orchestrator each tick until `owner-questions --close` |
| `budget-ok [--usd <dollars>] [--reply <id>]` | the user's go-ahead at a `BUDGET_PAUSE`: the checkpoints up to it count as passed. Once the budget is spent, only a larger one (`--usd`) lifts it. With `notify.replies_command`, `--reply` names the user's reply that gave it. Only on the user's own word |
| `time-tests [--minutes N] [-- <command>]` | times one test run in a fresh detached worktree of `main` (hooks off, `CI=true`, the port lock held): the command after `--`, run without a shell, or `merge.verify_setup` and every `merge.verify_commands` entry. Prints the time, the CPU it used and its peak memory, the `heavy_slots`, `max_active` and `merge.verify_minutes` it suggests, and the `set` lines that apply them; writes `test-timing.json`. It applies nothing |
| `hold <n> <reason>`, `release <n>` | keeps an item out of the queue, and frees its slot; or puts it back in the queue, where a worker that was held carries on in its workspace once the caps give it a slot |
| `unblock <n> [--after <n>...] [--early]` | changes what an item waits on, in `config.json` or `state.json`, over any `edit` of the same field |
| `nudge <n> <text>`, `say <target> <text>` | types a message to worker `n`, a role, `workers`, `roles`, or `all`. `say` types only where a session runs (with review jobs, a Reviewer slot's is its running job's) and names each window it skips: one without a session shows a bare shell |
| `decide --ticket <n> --title <t> --body-file <f> [--minor] [--theme <word>]` | records a default as a sub-issue of the decision index, or as a numbered section of the `decisions.file` log. In the log, `--decided-by` names who decided; a date or time at its end is dropped with a `NOTE`, since the time comes from the clock. `--minor` (log only) writes `## D-<n> (minor): <title>`, which stays in the log and never reaches Jira. `--theme` (log only) groups it in the digest |
| `decisions --digest` | read-only, with `decisions.file`: per theme, or without one per ticket's parent in the Jira snapshot, else per ticket, the count and titles of the decisions that aren't minor, then how many are minor, as markdown |
| `human --title <t> --body-file <f>` | adds a numbered item with plain steps to the human checklist |
| `human --amend H-<n> --body-file <f>` | with the checklist file (`tracker: jira`): gives an item new steps, and keeps its title, the state of its first checkbox, and every line starting `Answer:` |
| `human --gate-pr <pr> --title <t> --body-file <f>` | with the checklist file: adds the item, and keeps the PR out of the merge queue until `human --done` ticks it; a PR in the queue is taken out first |
| `human --done H-<n>` | with the checklist file: ticks the item's first checkbox, its completion box, and releases every PR it holds. Only this releases a gate: a box ticked in the file doesn't. Run it only on the user's own word; `orch.py` and the hook refuse `--gate-pr` and `--done` in every session the run starts |
| `notify <text>` or `notify --file <f>` | with `notify.command`: writes the message to `notify/outbox.jsonl` and sends it. A failed send is retried each tick; after three failures the tick prints `NOTIFY_FAILED`. Nothing is sent while a `notify` key differs from its trust record |
| `roles start`, `roles adopt`, `roles retire [--stop]`, `roles list` | starts, records, stops watching (and with `--stop` ends), or lists the Reviewer and Merger sessions |
| `review <pr>` | sends a PR the orchestrator opened itself to the Reviewers |
| `health [--act]`, `reviewers [--assign]`, `budget` | runs one of the tick's checks on its own |
| `snapclean [--apply]` | lists, or deletes, the roles' source snapshots of merged or closed PRs |
| `switch-model <n> [--force]` | restarts worker `n` into the configured model, keeping its session |
| `fresh-session <n> [--force]` | restarts worker `n` in a new session; the old one's credits still count. While a process in its worktree has its heavy-run lock file open, this and `switch-model` don't switch: they print `WAIT`, and a later tick or round switches once the slot is free (Linux reads `/proc`; elsewhere `lsof`, when it's installed; with neither, nothing is checked). `--force` switches at once |
| `rerender` | rewrites the active workers' briefs after a rule or config change |
| `set <key> <value>`, `rule add <text>`, `rule list` | changes the config without hand-editing JSON, and records a trust key it changes |
| `report [--json]` | the finish summary: items, PRs, lines, decisions, hours, AI credits and dollars; with `forge: bitbucket`, the observed merge-queue wait and build times; and each worktree under `worktree_root` that no item names, with its branch. It ends within five minutes: a read that takes longer is named on a `REPORT_TIMEOUT` line, left out of the numbers, and the command exits 1 |
| `progress [--json]` | the table every report starts with: stories, remaining, in progress, PRs merged, PRs in review, AI spend (against the budget), the estimated cost to finish, and the ETA. It ends with the dashboard's address, or, when nothing serves it, the command that does, for the user to run; never run it yourself, not even in the background. It reads the run folder and the spend, never GitHub, Jira or Bitbucket |
| `dashboard [url]`, `dashboard serve [--port N]` | the run dashboard's address (or, when nothing serves it, the command that does), or serve it from this terminal until Ctrl-C. `serve` is for the user's own terminal, not the orchestrator's |
| `loop start`, `loop run [--once] [--dry-run]`, `loop status`, `loop stop` | with `events`: starts the loop from the orchestrator's workspace, runs it (or one round), checks it (`LOOP_OK`, `LOOP_STALLED` with the commands a long round waits on, or `LOOP_STOPPED`), or ends it. After `LOOP_OK`, `loop status` prints the progress watch's current findings from `logs/watch.json` (`VERIFY_WAITING`, `CI_WAITING`, `BLOCKED_CHAIN`, `NO_PROGRESS`, `FALSE_ALARM_AGAIN`, and each wait past `merge.stall_minutes`), or `WATCH_STALE` when no full tick has checked for two ticks. The loop runs the code it started with: when its scripts change on disk, a round says `ATTENTION loop` once per change, and it never reloads itself |
| `merge-retry <pr> [--false-alarm [--reason <t>]]` | lets the merge step run CI, or its local verification, again on a head that failed or got stuck, and stops comments from other accounts until now from holding the merge. With `--false-alarm` (GitHub's scripted merge), only the failed merge run at the PR's current head goes: every hold stays, the false alarm is recorded (`FALSE_ALARM_AGAIN`), and the worker's pending `RERUN:` question about that PR gets a fixed answer, that its run starts again when a slot frees. With `forge: bitbucket`, a PR that left the queue joins it again at the same head; one still on its way into the queue, or in it, does that if it leaves at that head |
| `verify-run <pr> <head> --job <id> [--full] [--no-retry]` | the local verification of one PR head, or with `main` of main's tip (`--full`: every command); the merge step starts it, so you don't |

Run `tick --dry-run` once before the first real tick. After `rule add` or `set`,
run `rerender`, then `say workers` to tell them to re-read their brief.

## Jira and Bitbucket

A run whose work lives in Jira Cloud and whose code lives in Bitbucket Cloud sets
`"tracker": "jira"` and `"forge": "bitbucket"`. Both default to `github`, and no
other pair is accepted. Start from `assets/config.jira-bitbucket.example.json`.
Items are Jira keys such as `ACME-12`; PRs are still numbers. GitHub is never
called: the board, the Actions budget, GitHub's shared-failure reading and its
rate limit are off, and a GitHub call on any path fails instead of running.

Scripts never call Jira. You, the workers and the Reviewers read and write Jira
through the Atlassian MCP server in the repository's `.mcp.json` (list it in
`copy_files`). The tick reads only the snapshot you import with `jira-import`.
Bitbucket is reached only through `bb_api` in `orch.py`. Each call is https to
`api.bitbucket.org`, inside the run's repository or `/2.0/user`, and on a fixed
list of reads and writes. The bitbucket.org Git credential goes to `curl` only as
one config line on its standard input. curl runs with `-q` and follows no
redirect. The only writes are comments, replies, resolves, adding a PR to the
merge queue, and taking one out.

The keys:

| Key | What it does |
|---|---|
| `jira.epic` | the epic's key; fills `epic`, which must agree when both are set. `parents` defaults to `[epic]` |
| `jira.site` | the Jira host, such as `example.atlassian.net`, named in the briefs |
| `jira.work_types` | issue types that are work (`Story`, `Bug`, `Task`); any other type, Sub-tasks included, is walked through and never queued |
| `jira.record_parents` | keys whose children are the owner's records, such as a plan's decision tasks: never queued |
| `jira.assignee` | the account id workers assign their Story to when they claim it |
| `jira.followups_parent` | where workers and Reviewers file follow-ups |
| `jira.records_mode` | `description` (the default): you mirror the decision log and the human checklist into `jira.records_issue`'s description. `per-entry`: each decision and checklist item becomes its own issue, under `jira.decisions_parent` or `jira.human_parent`; a description holds at most 32,767 characters, which a long run outgrows. Switching to `per-entry` creates every entry as its own issue, whatever the description holds |
| `jira.records_issue` | description mode: the issue whose description you mirror the decision log and the human checklist into (`JIRA_SYNC`) |
| `jira.decisions_parent`, `jira.human_parent` | per-entry mode, and needed there: the issues each decision's and each checklist item's own issue goes under. Their children are records, as `jira.record_parents`' are, never work |
| `jira.stale_minutes` | how old the snapshot may be before `JIRA_STALE` stops new starts (30) |
| `jira.todo` | `false` turns `JIRA_TODO` off; on by default. An object may name `review_statuses` (the status names that count as in review), `ready_statuses` (the names of a ready status, since Backlog and To Do share the `new` category), and `follow_children` (child issue types, such as a test Sub-task, that move to Done with their parent). Any other workflow name stays in `policy.md` |
| `bitbucket.workspace`, `bitbucket.repo` | the repository; `repo` defaults to `<workspace>/<repo>` and must equal it |
| `bitbucket.main_branch` | the branch PRs merge into (`main`) |
| `bitbucket.required_status_keys` | required: the commit status keys CI must report `SUCCESSFUL` on a PR's head. Anyone with write access can post a status, so only these count. `bb-smoke` shows the keys on main's head, which carries the merge queue's own key |
| `bitbucket.run_account` | the run account's uuid, as `/2.0/user` names it; a credential for another account fails every ownership check |
| `bitbucket.trusted_accounts` | uuids whose comments, tasks and change requests wake a worker; anyone else's reach you as `OUTSIDE_COMMENT` and hold the merge |
| `bitbucket.comment_prefix` | the marker every comment the run posts starts with (`[Agent]`); a label for people only, never a reason to trust a comment |
| `bitbucket.pr_tool_hint`, `bitbucket.ci_hint` | how workers open a PR, and read a failed build, in this repository |
| `bitbucket.merge_commands` | the repository's own queue scripts; the hook refuses them in every session |
| `merge.title_prefix` | the prefix every run PR's title starts with, `<prefix> <KEY>: <summary>`; needed with `merge.enabled` |
| `merge.skip_prs` | PR numbers the merge step leaves alone, in place of GitHub's `orchestrator-merge` label; the merge step reads it again once the tick holds the run lock |
| `merge.flaky_signatures` | known flaky queue build failures, each `{"name", "pattern", "paths"}`: a regular expression for the failed step's log, and globs of the area such a failure belongs to. With it, a PR that leaves the queue waits for `merge-classify` instead of going back to its worker. Off by default |
| `merge.classify_minutes` | how long a departure waits for `merge-classify` before its worker hears (30) |
| `human_checklist.file` | the checklist file (`<run>/human-checklist.md`); with `tracker: jira`, `human` and `HUMAN:` questions write `H-<n>` items there. A `HUMAN:` question's first line is the item's title, cut at a word past 200 characters |
| `reviewers.auto_start` | `false` starts no review job until you set it to `true` |

`decisions` needs `decisions.file`, the `D-<n>` log; `allow_merge_without_ci` and
`hooks: false` are refused. The hook refuses `bb-review` and `bb-resolve` in every
session except a Reviewer slot that holds a running review job, and any command
that names `ORCH_TARGET`, `ORCH_RUN_DIR`, `ORCH_HOOK` or `ORCH_BRIEF`, the
variables it and `orch.py` tell sessions apart by. Every session runs as the same
user, so this stops a worker's direct commands, not a script it writes and runs. The run folder also holds:

```text
jira/snapshot.json   # the last complete import: every issue's summary, status and its category, type, parent,
                     # blockers, and assignee's account id
jira/pages/          # where you save a search's pages; jira-import deletes the ones it imported
jira/pending.json    # items whose PR merged before Jira showed them Done
jira/synced.json     # the last D-<n> and H-<n> you mirrored into jira.records_issue
jira/records.json    # each entry's own issue (per-entry mode) and the revision Jira holds of it
reviews/<pr>.json    # each review job's record: head, patch id, verdict, its comments
merge-queue.json     # each PR's merge-queue attempt: posting, pending, queued, merged, left, unsure, ui, gated; its place
                     # in the queue, when the tick first saw it there and its build, and why it left
merge-retries.json   # each head that joined the queue again after leaving it, by `merge-retry` or as a flaky build
bb-commits.json      # full commit ids of the PRs' short ones
```

The commands:

| Command | Does |
|---|---|
| `jira-jql [--delta [--window-minutes N] [--subtree <key>,...]]` | prints the search: the epic's whole tree, or with `--delta` the tree, every snapshot key, and every blocker they name, updated in the last N minutes (by default since the snapshot was complete, plus a margin). `--subtree` adds each key's whole subtree, whatever changed in it: `issue in portfolioChildIssuesOf("<key>") OR parent = <key> OR key = <key>`. It checks each key first, creates `jira/pages/`, and says to save the pages there |
| `jira-import <page>...` | publishes every page of one full search as the snapshot, or nothing: it refuses a set whose last page names a next page, whose pages overlap, whose count differs, or with a malformed key or field, and an issue without its `parent` field unless it's the epic. When no issue has `parent`, or none has `issuelinks`, it says the search used the compact view. Once the snapshot is written, it deletes the page files that are regular files directly in `jira/pages/`, judged by their resolved paths; a page anywhere else stays |
| `jira-import --delta --window-minutes N [--subtree <key>,...] <page>...` | merges one delta search into the snapshot by key, and takes the status of blockers outside the tree from it; refused without a complete snapshot, when the snapshot is older than N minutes less a minute, or when an issue enters the epic's tree that the search can't vouch for, because a delta doesn't bring what lies under it. A Sub-task may enter, and so may a level-0 issue (a Story, Task or Bug) directly under a `jira.record_parents` key. With `--subtree`, so may an issue in the pages that is a listed key, or whose parent chain reaches one; a listed key the snapshot knew as an outside blocker, and the issues under it, move into the tree first. Any other entering issue refuses the whole import, and the refusal names the `jira-jql --delta --subtree` search to run. So does an issue the snapshot holds in a listed key's subtree that the pages lack: the subtree search lists all of it, so that issue was deleted or moved, and only a full import tells which |
| `jira-synced [--decisions D-<n>] [--human H-<n>] [--map <id>=<key>]... [--updated <id>]...` | records what you mirrored into Jira, each entry at its revision now. Description mode: `--decisions` and `--human`, the last entries appended to `jira.records_issue`. Per-entry mode: `--map D-12=ACME-345`, the issue you created for an entry; it refuses an id that isn't written, a minor decision, a malformed key, and a key or an id mapped already. Both: `--updated H-2`, an entry whose Jira copy you brought up to date. Nothing is written unless every part checks out |
| `bb-smoke` | read-only: the account, the open PRs, the statuses on main's head, and the merge queue's state |
| `bb-ci --pr <pr>` | CI on the PR's head; exits 0 passed, 1 failed, 2 waiting |
| `bb-review --job <id> --pr <pr> --head <sha> --verdict <v> --body-file <f> [--findings-file <f>] [--dry-run]` | a review job posts its review: a summary ending in its marker, one inline comment per finding, the record, and its result file. Only that job's own session may. Run again after a failure, it posts only what is missing. It refuses `--verdict blocking` when the findings file has no blocking finding and no blocking finding of an earlier review that checks out is still open on the PR |
| `bb-reply --pr <pr> --to <comment> --body-file <f> [--dry-run]` | a worker's reply on its own PR |
| `bb-resolve --pr <pr> --comment <id> [--dry-run]` | resolves a comment: you any comment but a review finding, a review job a finding of its own PR too |
| `merge-classify <pr> --log-file <f>` | with `merge.flaky_signatures`: classifies the queue build a PR left the queue with, from the failed step's log you saved. A signature's pattern matches the log, the PR's changes (from its merge base with main, each path as git stores it, and a rename as both its paths) touch none of that signature's `paths`, and the head had no flaky retry yet: the PR joins the queue again at the same head (`RERUN_SUGGESTED`), with every hold still in place. Otherwise its worker gets the build (`NOT_FLAKY`). It refuses a PR whose head or recorded build moved since it left. It reads at most 5 MB of the log, runs only the patterns on it, and prints only a signature's name |
| `release-pr <pr>` | takes a PR off `merge.skip_prs`, as `set` would, and drops its `held`, `left` or `cleared` record at a head the PR no longer shows; a record of an add that may still land stays for the merge step. Prints `RELEASED` |

A review counts only while its summary comment stands as posted: by the run
account, after its job began, unedited, with the marker of its record. Each
finding's own comment ends with a marker naming its job and whether it blocks. A
non-blocking finding stops holding the merge only through that marker, on an
inline comment by the run account for a review that counts, never through the
record's list. A review job dealt again at the same head keeps the first
attempt's start time (`reviews/jobs.json`), so `bb-review` reuses what that
attempt posted. The merge step never dequeues or counts a `merge-queue.json`
entry whose PR isn't one of the run's; it holds the entry and says so. The merge
step adds a PR to the main branch's merge queue only after all of these: every
required status key is `SUCCESSFUL`; the latest review is `ready` with no
blocking finding, at the head or the same patch; no re-review request is open;
no trusted account's comment is
unresolved, other than review summaries and non-blocking findings; no task is
open; no participant requested changes; nothing came from an untrusted account
since the last `merge-retry`; the title has its prefix; the head merges cleanly
with main; and the queue reads `ACTIVE` right before the call. The same call
merges at once when the queue isn't active. When Bitbucket refuses the call
because the branch has a merge queue, the step keeps a `ui` record at the head
the gates passed and prints `MERGE_UI` with the PR's link. A person presses "Add
to merge queue", and the next tick follows the PR in the queue at that head. The
step asks again each tick while the gates pass, and withdraws the request when
one fails.

The tick asks a worker to rebase a PR that conflicts with main, or carries a
merge commit, only while the PR has no merge-queue record in `posting`, `pending`
or `queued`: a push wouldn't reach the queued PR. A queued head that conflicts
with main is named on its own `ATTENTION merge` line instead.

A ticket can have several PRs. Before it checks the workers, each tick lists the
run's open and merged PRs from branches `<branch_prefix>/<KEY>/<slug>`, and adds
one from a branch other than the ticket's own to the ticket's `prs`, saying
`EXTRA_PR` once. The first list holds every such PR; later ones only those
updated since the day before the last list, unless the run has new items. Two
checks then use every PR the run knows of a ticket:

- **Complete:** a PR merged, every other one merged or closed without merging,
  and the worker closed, parked, or reporting `done`. Jira's status doesn't
  count. Only a complete ticket is asked for its Jira move (`JIRA_TRANSITION`),
  until Jira shows it Done; so a ticket split into several PRs waits for the
  rest.
- **Done for an `after` or an early start:** complete, skipped, or closed or Done
  in Jira while none of its run PRs is open. Any session can move a Jira issue,
  so a `Blocks` link whose issue Jira shows Done still holds its dependent while
  that issue has an open run PR.

With `jira.todo` on, each tick also lists the Jira upkeep the run owes, as
`JIRA_TODO` lines, from the snapshot and the run's state; the next import clears
a line once Jira shows the change. For each item the run works on, at most one
status line, in this order: an open PR whose issue isn't in one of
`review_statuses`, when they are set; a started worker whose issue is still in the
`new` category; a queued item whose `new` issue isn't in one of `ready_statuses`,
when they are set. Done is
`JIRA_TRANSITION`'s. Then an assignee line when `jira.assignee` is set and the
issue has another assignee or none. With a fresh snapshot only: a parent that
isn't work, such as a Feature, whose children are all Done, or one still in
`new` with a child in progress; and each child of a complete item whose type is in
`follow_children`. At most 20 lines, then a count of the rest. The lines hold
only keys and status names from Jira.

While a PR is in the queue, Bitbucket freezes its head: a later push to its
branch doesn't show on the PR, and the queue merges the frozen head without the
push. Each tick reads the run's branch heads with `git ls-remote`. When a queued
PR's branch has moved, it takes the PR out of the queue, and queues it again
only after a branch read in a later tick agrees with the PR's head and that head
passes the gates. It saves that guard in `state.json` before the take-out call,
so a tick killed right after it still keeps the old head out. When the
branch heads can't be read, nothing is taken out, and no worker is parked.

Each tick stores a queued PR's place in the whole queue, other teams' PRs
included, and the tick that first saw it there and first saw its build; `status`
and the `SUMMARY` show `queued <place>/<length> for <m>m`, and `report` the median
and 90th percentile of the wait and the build of PRs that merged, apart. Ticks come
minutes apart, so these are observed times. In queue order, it checks each queued
head against main with `git merge-tree` and names one that conflicts, once per pair
of heads: the queue's build fails on it at the front.

A PR that leaves the queue without merging gets one outcome, recorded in its
record's `outcome`, which only the merge step and `merge-classify` set:

- `retry`: `merge-retry` ran while it was queued (`retry_pending`), or
  `merge-classify` found a flaky build. It joins the queue again at the same head,
  and a parked worker stays parked. A gate that stops that add, or a refused add,
  turns it into `return`, with the gate's reason.
- `classify`: `merge.flaky_signatures` is set and the head had no retry yet. The
  worker hears nothing until `merge-classify` runs, or `merge.classify_minutes`
  pass; a parked worker stays parked meanwhile, and its slot goes to new work.
- `return`: everything else. The worker gets the queue build's link, and a parked
  one restarts in the next free slot. A second failure at a head that had a flaky
  retry is `NOT_FLAKY` at once.

A parked worker also comes back when its PR's head moved, the PR closed, or the
merge call's answer was lost (`unsure`). An `unsure` record is never posted again
on its own: only `merge-retry` does that. Each tick still looks for proof that
the call landed: a PR in the queue at the recorded head is followed there as
`queued` (and taken out when its head or branch moved), a merged one counts as
merged, and a closed one drops the record.

A PR that waits on a checklist item (`human --gate-pr`) joins no queue: the merge
step checks the gates before any add, and reads them again right before it. When
the PR is in the queue, or an add may still reach it, the step takes it out with
the same call as for a moved head and
prints `MERGE_HOLD #<pr>: waits on H-<n>; taking it out of the queue`; only once a
later read shows it out of the queue, with no add on its way, does it print
`MERGE_HOLD #<pr>: waits on H-<n>`. Its record is then `gated`, which keeps a
parked worker parked. After `human --done`, the PR goes through every gate again.

Decisions and checklist items reach Jira through you. `JIRA_SYNC` names what Jira
lacks, minor decisions aside, at most 20 ids a line. In description mode, the
entries past the watermarks, as runs such as `D-1..D-3, D-5`, for
`jira.records_issue`'s description; in per-entry mode, each entry without an issue
of its own. Each checklist item has a revision, 1 when written and one more for
each `human --amend` or `human --done` that changed it; an entry Jira holds at an
older revision is listed to update, in either mode.

### Jira and Bitbucket facts

What Jira Cloud, Bitbucket Cloud and the Atlassian MCP server do that a run
plans around.

Jira:

- A description holds at most 32,767 characters. A long run's decisions and
  checklist outgrow one issue, so use `jira.records_mode: per-entry`.
- In some issue hierarchies a Task can't sit directly under an Epic, while a
  Feature can. Put `jira.decisions_parent` and `jira.human_parent` where the
  hierarchy allows their children.
- The search's compact view leaves out `parent`. Ask for the fields `jira-jql`
  names; `jira-import` says when a page set came from the compact view.
- The MCP server's transition call takes a transition id, not a status name.
  List the issue's transitions first.
- Backlog and To Do share the `new` status category, so the category alone
  can't tell a ready issue from a backlog one. `jira.todo.ready_statuses` names
  the ready status.
- Some transitions refuse until a field is set. Set it with an edit first, then
  move the issue.
- Site automation may create a child on its own, such as a test Sub-task when a
  Story moves. List an issue's children before you create one.
- An epic's progress counts only its direct children, so a Feature stays open in
  that count until you move it, whatever its Stories show.
- The MCP server has no delete call. Close a mistaken issue instead.
- A long bulk edit can outlast the OAuth sign-in. Edit in small batches, and
  read each result back.

Bitbucket:

- `POST pullrequests/<id>/merge` merges at once unless the branch's merge queue
  is `ACTIVE`, so the merge step reads the queue's state right before each call.
- Some credentials can't add a PR to the queue through the API. The merge step
  then asks for the web page's "Add to merge queue" button (`MERGE_UI`).
- A queued PR's head is frozen: a push to its branch doesn't reach it.
- The queue builds one PR at a time, other teams' PRs included, so a PR's wait
  in the queue can be longer than its build. `report` shows the two apart.
- A merge task URL that answers 400 has ended. Read the PR for the outcome.
- `pullrequests?state=` is ignored when `q` is present, so put the state in `q`.
- A resolved comment can come back as `"resolution": {}`, so any value other
  than null counts as resolved.
- The MCP server's step-log read names its input `stepUuid`, while the step list
  calls the same value `uuid`, and its page argument is a string.
- `bb_api` has no rerun call. A queue build runs again when the PR joins the
  queue again (`merge-retry`, `merge-classify`), or from the build's web page.

## The progress table and the dashboard

After every tick and every local round, `orch.py` writes `dashboard/snapshot.json`
from the run folder alone. It reads no GitHub, Jira or Bitbucket, so it can run
every round. It
also adds a point to `dashboard/history.ndjson` every five minutes, or at once
when a number moves. `progress` and the dashboard read the same numbers:

- **Stories** are the run's items: the config's, the queued ones, and the ones
  the tick found under the parents. Items closed before a worker started, and
  follow-ups in the backlog, are counted apart.
- **Remaining** are the stories not done: running, parked, queued, held, and to
  triage.
- **In progress** is the running workers, plus the parked ones whose PR waits in
  Bitbucket's merge queue.
- **PRs merged** and **PRs in review** are the run's PRs as the loop last
  recorded them. Each open PR's stage comes from the review jobs, the merge
  step, Bitbucket's merge-queue records (`merge-queue.json`), and the review
  verdicts. The stages are: waiting on a person, waiting for review, reviewing,
  changes asked, failed, in CI, verifying, in the merge queue, or ready. At the
  finish, `report` counts merges on the forge.
- **AI spend** is the last tick's reading, never below its highest, and its share
  of `budget.usd` with any pause. `progress` reads it fresh.
- **To finish** is what the rest should cost at the run's own rate: the spend so
  far per story, a closed story counting one and a story in progress half,
  times the stories left; and the total, marked when it passes the budget. In
  tokens under Claude Code or Codex without prices. Until a story closes, there is none.
- **ETA** covers the stories left that don't wait for a person, and says how
  many held ones it leaves out. From the third
  closed story on, it divides them by the run's pace: closed stories per hour
  since the first worker started. Before that, it multiplies the average
  story's time from start to close by the waves of `max_active` left. Until a
  story closes, there is no ETA.

The dashboard shows the snapshot as a single read-only page in five dashboard
types the user switches between: executive, gamified, SaaS admin, matrix and
intelligence. Keys 1 to 5 switch it, and the page remembers the choice. Every
type leads with the seven numbers, then what waits on the orchestrator. Below
that it shows the workers, the PRs by stage, the plan, the agents, the spend,
the activity and the machine. Items and PRs link to the run's tracker and forge (GitHub, or Jira and
Bitbucket). Jira keys show as they are, numbers as `#n`, and a Jira run with no
`jira.site` shows keys with no link. The page reads the snapshot every five
seconds while its tab is open. It says so when the loop stops or can't be
reached.

How it runs is the user's answer to preflight step 10's seventh item.

- **`"dashboard": {"serve": "loop"}`** (with `events: true`): `loop run`
  serves it in a thread of its own process. `loop start` and `loop status` print
  its address.
- **`"on-demand"`** (the default): nothing listens. `progress`, `loop start` and
  `dashboard url` print the command that serves it:
  `python3 <orch.py> --dir <run folder> dashboard serve`. The user runs it in a
  terminal of their own and stops it with Ctrl-C. The orchestrator never runs it,
  not even in the background.

Set `dashboard.serve` during a run, and the loop starts or stops serving after
its next round. A server counts as running while its process lives and its port
answers.

Either way, the ticks and rounds keep the snapshot current.

The server is in `scripts/dashboard.py`, and it is guarded:

- it binds 127.0.0.1 only;
- it answers only under a secret path, `/<token>/`, and only to a loopback
  Host header. The token is new each time the server starts, so an address
  caught while the server was down opens nothing afterwards. `orch.py
  dashboard` prints the current one. After six failed reads in a row, an open
  page stops asking and says so;
- it serves only GET and HEAD, the built files in `assets/dashboard/`, and the
  snapshot;
- its content security policy allows only the page's own scripts, styles and
  requests.

Nothing on the page acts on the run, so a person can't change the run from a
browser tab. The page's source is `dashboard/` at the repository's root. Its
README says how to build it.
