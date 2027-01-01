# Events instead of schedules

How a run with `events: true` in its config decides when a model is needed.

Paths are relative to the `cng-orchestrate` skill folder.

## Events instead of schedules (`events: true`)

On one two-day run, Claude Code's 5-hour usage limit stopped the run
twice in eight hours. Each call reads the session's whole context. The Reviewer, Merger and orchestrator
woke on a timer, read GitHub, and kept the output, so their context grew with every poll: the Reviewer
reached 284k tokens after 100 five-minute polls, and calls made with 200k tokens or more were half the
spend. With `events: true` in the config, a script decides when a model is needed and types one short
message into the session that needs it. Every session still runs in its multiplexer workspace.

- **The loop.** `orch.py loop start`, run from the orchestrator's workspace, opens an "Orchestrator loop"
  workspace that runs a full tick every `loop.tick_minutes` (10), and a local round (questions, the
  fresh review-loop session, review jobs) between ticks when a hook reports something, a question
  arrives, or a review job writes its result file, at most every `loop.min_gap_seconds` (90). It writes every line to
  `logs/tick-latest.txt`, and types into the orchestrator's session only when a line needs judgment,
  naming the line codes and `logs/wake-latest.txt`. The same complaint wakes it once per
  `loop.repeat_minutes` (120). The orchestrator keeps no tick schedule; see SKILL.md, "Run the loop". Each `gh`
  call gets two minutes, then fails as a refused call does, so a hung one can't hold a round. `loop status`
  says `LOOP_STALLED` when a round runs longer than a tick (and than three `loop.min_gap_seconds`), and names
  the commands the loop waits on. A live loop isn't proof the work moves, so each full tick also checks progress:
  - a failed merge run is a named wait every tick, and `VERIFY_WAITING` or `CI_WAITING` after
    `merge.failed_minutes`;
  - a wait that holds other items while worker slots are free is `BLOCKED_CHAIN`;
  - nothing moving for `loop.quiet_minutes`, with work open and nothing running, is `NO_PROGRESS`;
  - a worker whose PR waits on it (a failed merge run, a blocking review at its head) is nudged with the reason
    after `health.worker_minutes`, even in the review loop.

  `loop status` prints the current findings. When its own scripts change on disk, a round says `ATTENTION loop` once; it
  never reloads itself, so read what changed and restart it.
- **The Manager** (preflight step 10, `manager.enabled`). One more session, started with `orch.py roles start
  manager`, that does no ticket work. Every `manager.minutes` (10) its own schedule runs `orch.py manager-check`. When
  the check names something that has waited 10 minutes since the loop raised it (a finding, a wake or question nobody
  answered, a stopped loop, a relayed answer nobody read), the Manager runs the `manager-tell` the line gives. That
  re-delivers it in orch.py's own words, once per 30 minutes. It also keeps the owner's questions (`ask-owner`), so the
  owner can ask it what waits and answer there. Its harness lets it run only `<run folder>/bin/manager`, and it
  never passes on text it read.
- **Hooks.** `orch.py` writes hook entries into the git-ignored `.claude/settings.local.json` of each
  worktree it makes, and of the main checkout before a review job starts there, keeping whatever that file
  already holds. Copilot CLI and Claude Code read it beside the committed settings, which this workflow leaves alone, so
  nobody else's sessions run them. Each entry runs `scripts/orch_hook.py`
  only when the session's environment has `ORCH_HOOK`, which only `orch.py`'s launch commands set, and only
  with `events` (or `hooks: true`); any other session in that checkout reads the hook's input away and goes
  on. They
  record when a session starts, takes a prompt, and ends a turn, and the PR that `gh pr create` opened, in
  `events/<target>.ndjson`. After a compaction or a resume, they tell the session where its brief is. They
  refuse a merge of `main` into a branch, `gh pr merge` from a worker, `gh pr update-branch`, a Copilot
  review request, and another agent session (`claude`, `codex`, `copilot`), which could run outside these
  hooks. They catch ordinary commands and are no sandbox. Codex gets the same entries on its launch command, not from the file. A session started before the entries were written reports no events; the checks then read
  the session log and the screen, as before.
- **PR wakes.** A worker in the review loop creates no schedule. The tick reads its PR (the PR object with
  an ETag, so an unchanged PR costs no rate limit; the reviews and comments in full only when the PR's
  `updated_at` moved) and types one message when a new review or comment arrives or `CI gate` fails. The first look at a PR tells of
  every review and comment already there, but the run account's own conversation comments, so a review that came
  before it still reaches the worker. Reviews and inline comments count by ID, because a pending review's comments
  keep the IDs they were drafted with. A
  withheld or cancelled gate, which fails with no failed job, wakes nobody, and neither does a job GitHub never
  started (it has no steps, as every job has under a billing block). A comment the worker's own command posted
  doesn't wake it: the hook records the comment `gh pr comment` or a `gh api` POST created, and only that one, by
  repository, PR and ID. Only reviews and comments from
  accounts that can push to the repository wake a worker or hold the scripted merge. The collaborator permission
  API decides (admin, maintain or write), because `author_association` doesn't: a read-only collaborator is a
  `COLLABORATOR`. Anyone else's reach the orchestrator once, as an `OUTSIDE_COMMENT` line, and the workers' briefs
  tell them to act only on comments from accounts that can push. The message holds numbers and
  plain words; the links go in `wakes/<n>.md`. A wake with no reply after 20 minutes is typed again, up to
  three times.
- **A fresh review-loop session.** When a worker's status turns `review-loop` and it sits idle, the tick
  stops its session and starts a new one from `prompts/<n>-loop.md`, the loop and the rules without the
  plan and build steps. `worker_compact_at` (a fraction of the context window) makes a session compact
  earlier: `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE` under Claude Code, `COPILOT_BACKGROUND_COMPACTION_THRESHOLD`
  under Copilot. Codex has no such setting here.
- **Review jobs.** For each PR that waits for a full review, the loop starts a fresh Reviewer session in a
  kept Reviewer workspace with a short job brief (`roles/jobs/review-<pr>-<sha>.md`), one job per PR, and
  stops it when its result file appears. Reviewer B and C take jobs at `reviewers.thresholds`. A local round
  deals jobs too, so a PR that opens or gets a new head, or a Reviewer slot that frees, starts a job within
  `loop.min_gap_seconds`, not at the next full tick. A local round learns of a new PR from the worker's status
  file or the hook's record of `gh pr create`, and below `loop.rate_floor` it deals none. It counts changes from
  when the last round began, so a result file written during a round starts the next one. A result file is a local change: the round that sees it
  stops the session (once its turn has ended, or `reviewers.result_grace_seconds` after the file appeared),
  frees the slot, and logs `REVIEW_DONE`. A job's process gets `reviewers.start_grace_seconds` to show before
  a missing one counts as dead. A job waiting on its background rubber-duck and security agents isn't idle:
  their log writes count as activity. A command it starts in the background doesn't count, so its brief says
  to wait for one inside the turn. A job that still sits idle for `reviewers.idle_minutes` without a result
  is stopped and dealt once more (`REVIEW_IDLE`); a second time at the same head raises `ATTENTION` and the PR
  waits for a person or a new head. A job whose process dies twice is dropped with an `ATTENTION` line and dealt
  again, the same way: a second drop at one head leaves the PR to a person. The health check leaves a job's
  idle time to this pass. Each decision to review reads the PR's head once and deals the job at that
  head; right before it starts, the loop reads the head once more, and a PR that moved waits for the next
  round (`REVIEW_WAIT`). A full tick judges every open run PR against GitHub's reviews; a local round keeps
  the judgement it made of a head and asks for the reviews of a new head only. A review at an earlier head
  counts when `git patch-id --verbatim` gives its change and the head's the same id. A review counts only at
  the head its job reviewed: the brief tells the job to post with `commit_id` set to that head, and a review
  whose job result names another head, with a different patch, counts for neither the review pass nor the
  merge, and a follow-up brief anchors at the head the earlier job reviewed. A PR that merged or
  closed is read once and remembered in `finished-prs.json`: the review, board, shared-failure and merge
  passes skip it (a closed one is read again after an hour, and while its worker works). When the PR
  already has a full review, the job is a follow-up: its brief links that review, the job checks its
  findings and what changed since, and it runs the rubber-duck and security passes only for a large change
  or one that touches authentication, permissions, money, or secrets. In an early pilot, those
  passes were half of a review job's cost. `reviewers.followup_effort` (such as `high`) lowers the effort of
  follow-up jobs only. `orch.py rereview <pr> --reason <text>` deals a new job at the PR's head even when a
  review covers it, with its own job id, result file and review, and the reason in its brief as data; the
  merge holds the PR until GitHub shows the review its result names, submitted after the request. A job
  result's `blocking` is a count; a list counts as its length, so an empty one is 0. While the run is
  paused at a budget checkpoint no review job starts (`REVIEW_PAUSED`); one already running finishes. A job
  result that says `blocking` with no blocking finding prints `ATTENTION review` and counts as `not-ready`.
- **The scripted merge** (`merge.enabled`). The tick gives the oldest ready run PR the `check` label,
  `merge.ci_slots` (1) at a time, counts only a `CI gate` that started after it, and squash-merges with
  `--match-head-commit` when the review job reported `ready` with no blocking finding, that review is the
  latest full review, covers the head, and was made at the head its job reviewed, no inline comment of it, no unresolved thread, and no other
  account's later comment objects (a `(blocking)` decoration counts unless the same line, or the next table cell,
  says right after it that it's fixed or resolved: `(blocking): fixed in <sha>`; the review job's brief asks for
  `(was blocking, fixed)`), no file it changes was merged after its CI ran, its `after` items
  are done, and no re-review request is open. Any read error holds the merge. A failed `CI gate` frees the slot and wakes the worker.
  A gate whose jobs GitHub refused to start for billing frees the slot too (`CI_REFUSED`), and the PR takes CI
  again once Actions runs (`ACTIONS_BLOCKED`). With the
  user's yes to `allow_merge_without_ci`, the proof is the merge step's own run of `merge.verify_commands` on
  the head merged with `main`, in a fresh worktree, instead of `CI gate`, started once the review passed
  (`merge.verify_after_review`): only the commands that cover the
  PR's files (every one when a file is neither text nor covered), none for a text-only PR, a failed command
  rerun once (`VERIFY_FLAKY`), and the full suite once on `main` before `ALL_DONE`;
  `references/mechanics.md` has the rules.
- **The dashboard.** `loop run` writes the run dashboard's snapshot after every round. With
  `"dashboard": {"serve": "loop"}` it also serves the page on 127.0.0.1, in a thread of its own process, so the
  page and the loop live and stop together; `loop start` and `loop status` print its address. On demand (the
  default), `loop start` prints the command the user runs instead. `references/mechanics.md`, "The progress table
  and the dashboard", has the rest.
- **Rules moved into the script:** holding `[reporter]` issues, filing `HUMAN:` questions on the
  checklist (once: when the add fails, the question is the orchestrator's, as a `QUESTION`), asking a worker
  to rebase away a merge commit, restarting a worker that drifted to another model (a Copilot sub-agent
  starting on its own model isn't a drift), removing `check` from a PR the merge step isn't running, lowering
  `max_active` after 20 minutes
  of load and raising it after an hour of calm, and `POLICY_CHANGED` when `policy.md` changes.

Without `events`, a run behaves as described in the rest of this skill, so a run in progress doesn't
change when the skill does. To switch a run in progress, in this order: stop each Reviewer with
`orch.py roles retire <role> --stop` if `reviewers.mode` is `jobs` (the default; with `session` the
Reviewers keep their sessions), and the Merger if `merge.enabled` is on (it's off by default, and then the
Merger keeps merging); set `events` (and `merge.enabled`) with `orch.py set`, run
`orch.py rerender`, start the loop with `orch.py loop start`, and delete the orchestrator's tick
schedule. Workers still running their 15-minute schedules get the same wakes; their next fresh
session has none.
