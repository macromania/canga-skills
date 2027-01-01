# Check what's possible first

The checks to run, in order, before the first worker starts.

Paths are relative to the `cng-orchestrate` skill folder.

## Check what's possible first

Do these before starting a worker. Report each result and say which checkout you
read it from. On a run with `"tracker": "jira"` and `"forge": "bitbucket"`, read
"With Jira and Bitbucket" at the end first: it replaces the `gh` reads below.

1. **Find the Reviewer and Merger, and start any that's missing.** With `events: true`, `reviewers.mode`
   `jobs` (the default) and `merge.enabled`, skip this step: the tick starts review jobs itself and merges
   itself. Check only that `orch.py roles list` shows no long-lived Reviewer or Merger session; stop one
   with `roles retire <role> --stop`. With `events: true` and `reviewers.mode: jobs`, never start a
   long-lived Reviewer: one stops the loop from dealing review jobs. With `reviewers.mode: session`, the
   long-lived Reviewers still review, so check them as below. Without `merge.enabled`, the Merger still
   merges, so check it as below.
   Without `events`, list
   workspaces with `orch.py mux list` and look for
   "Reviewer" and "Merger". For each one, read its session log (see
   `references/harnesses.md`) and check three things: its process is running, its
   schedule was created and not cancelled, and the schedule or the session's
   first prompts name this epic. Confirm each parent sits under that
   epic (`gh api repos/:owner/:repo/issues/<parent>/parent`).

   Record a session that already runs with
   `orch.py roles adopt <role> --workspace <uuid> --session <id> --prompt-file <f>`,
   so the tick can watch it. `adopt` refuses a session whose process doesn't carry
   `--session-id <id>` (or, under Claude Code, `--resume <id>`) on its command
   line, because the health check couldn't see it running. Once the user has answered step 10, restart that
   one with its session id and adopt it, and start a missing one with
   `orch.py roles start reviewer --prompt-file <f>` (or `merger`). That opens a
   workspace on the main checkout and launches the harness with the configured
   model flags. Without them, Copilot's managed organization settings pick the
   model, and on one run the Reviewers ran on a different model from
   the workers.
   Neither role edits code.

   Use these start prompts. Put the epic in the scheduled prompt itself, because
   a long-running session can compact away scope given only in an earlier turn.

   ```text
   Reviewer: Create a recurring schedule (manage_schedule, interval 5m) with
   this prompt, then run it once now: "Read <cng-review-pr SKILL.md> and follow
   it as your whole workflow, with Epic: #<epic>. Scope: only open
   PRs that implement a story or sub-issue under epic #<epic>; walk its native
   sub-issue tree on each run, because the tree changes. Skip every other PR and
   name it as skipped. Skip a PR that <owner> has already reviewed at its
   current head commit, or at a commit with the same `git patch-id --verbatim`.
   Once the orchestrator assigns PRs to you by message, review only those.
   Request no Copilot (AI) review. Delete each source snapshot you made once its
   review is posted. If no PR qualifies, say so briefly and stop."

   Merger: Create a recurring schedule (manage_schedule, interval 5m) with this
   prompt, then run it once now: "Read <cng-merge SKILL.md> and follow it as
   your whole workflow; where it says to review with cng-review-pr, read
   <cng-review-pr SKILL.md> and follow that. Do this for each open PR that closes an issue under epic
   #<epic>; walk its native sub-issue tree on each run. Take the oldest PR that
   is ready first, and never leave the CI slot idle while another is ready.
   Skip every other PR, and every PR labeled `orchestrator-merge`, and name it
   as skipped. Delete each source snapshot you made once its PR merges."
   ```

   `<cng-review-pr SKILL.md>` and `<cng-merge SKILL.md>` are the absolute paths
   that `orch.py skills` prints. Under Claude Code, write `CronCreate` (cron `*/5 * * * *`, recurring) where
   these prompts say `manage_schedule, interval 5m`. Add to the Reviewer's
   prompt "Make each source snapshot in <snapshot root>/review-pr-<n>/", and to
   the Merger's "Make each source snapshot in <snapshot root>/pr-<n>/", so
   `snapclean` finds them.

   Check each one within a minute: its events log should show the schedule
   created and a first run reading the epic's tree.
2. **Read the branch rules.** `gh api repos/:owner/:repo/rules/branches/main`.
   If the rules require an approval, the Merger can't merge a worker's PR
   unattended; record that as a default and put the approvals on the human
   checklist. Note whether the branch must be up to date (strict status checks):
   then every merge leaves the other PRs behind `main`. Only when the scripted
   merge runs (`merge.enabled`), gather what step 10's fifth question needs.
   First, which status checks the rules require: while they require `CI gate`,
   GitHub blocks every merge that skipped CI. Second, what the repository's CI
   runs on a pull request (its workflows under `.github/workflows/`, and the
   `make` or package scripts they call). Third, whether CI also runs on pushes
   to `main`. Read these; don't run the commands now.
3. **List the work.** `gh api repos/:owner/:repo/issues/<parent>/sub_issues --paginate`
   for each parent. Note open PRs that belong to the parents' stories but close no
   sub-issue; they're work too.
4. **Find work already underway**, following the repository's own guidance on
   concurrent work if it has any.
   Search open and merged PRs, `git log --all --grep`, `git worktree list`, and
   pushed branches with no PR. On the first run, two issues had pushed branches
   and no PR, one PR's worktree held seven commits nobody pushed, and a merged PR
   had already fixed half of a third issue. Resume that work in the worker's
   brief; don't start over.
5. **Sort the issues** into three groups:
   - **Code:** a worker can do it alone.
   - **CI:** it edits `.github/workflows/`, the `Makefile`, or CI scripts. These
     share files, so run them one at a time.
   - **Needs a person:** only the parts a person must do. Put each on the human
     checklist; the rest of the issue is still code or CI work.
6. **Set up the owner's records.** Create the decision index issue under the
   epic and put its number in `decisions.index` in the config, or set
   `decisions.file` to a markdown log in the run folder (`<run folder>/decisions.md`)
   when the user wants decisions kept off GitHub. Record every
   default you take now with `orch.py decide --ticket <n>`, naming the item it
   affects or the epic for a decision about the whole run, and every decision the
   user gave in the request with `--decided-by "the user"`. The human checklist opens with
   the first `orch.py human` call. Write each decision into the brief of the
   worker it affects.
7. **Check the machine and the multiplexer.** Run `orch.py machine` for cores,
   memory, load and free disk. Choose the multiplexer with `orch.py mux detect`,
   write it as `multiplexer` in the config, and prove it with `orch.py --dir
   <run folder> mux check`; a failed probe stops the run. With `events: true`
   the check also needs the orchestrator itself inside that multiplexer (on the
   run's tmux server; directly in a Rex pane), because the loop wakes the pane
   it was started from.
   Check the harness the sessions run on by its version (`claude --version`,
   `copilot --version`, `codex --version`); never start a session to test it, not even
   `claude -p`: a session starts only after step 10's answer.
   This step is for a new run: never change `multiplexer` on a run whose
   workers are running. If the user wants one
   with no adapter, write it as `references/multiplexers.md` says. Read what's
   listening with `lsof -iTCP -sTCP:LISTEN` or, on Linux, `ss -ltn` (the
   repository's docs should list its ports). List the fixed ports the
   workers will contend for, and plan a lock for each, or a port block per
   worker (`port_blocks`). Plan heavy-run lock files (`heavy_slots`) so only that
   many builds and browser suites run at once.
   Size the run from one timed test run, not a guess: run `orch.py --dir <run
   folder> time-tests -- <the repository's test command>` (or, once
   `merge.verify_commands` is set, `time-tests` alone). It runs once in a fresh
   worktree of `main` and prints the time, the cores and memory it used, and the
   `heavy_slots`, `max_active` and `merge.verify_minutes` that fit this machine,
   with the `set` lines that apply them. Apply them unless the user named a cap,
   record the numbers with `decide`, and say them in your first report. A run
   that fails (`TIME_TESTS_FAILED`) is too short to size from: time a command
   that passes.
8. **Check the disk.** Each worktree takes 1–3 GB once its dependencies are
   installed, and Docker build cache grows with every image check. On one
   run, 78 worktrees (111 GB) and 29 GB of build cache filled a 926 GB
   disk mid-run, and Docker BuildKit failed with input/output errors. Read
   `orch.py machine` (or `df -h /System/Volumes/Data` on macOS, `df -h ~` on
   Linux) and `du -sh <worktree_root>`. Remove worktrees under `worktree_root`
   that no live session uses (`lsof -d cwd`, or on Linux
   `ls -l /proc/*/cwd 2>/dev/null`). First save
   each one's tracked changes with `git diff HEAD --binary` to a patch outside
   the repository, and its untracked files in one archive with
   `git -C <worktree> ls-files --others --exclude-standard -z > <list>` and
   `tar -C <worktree> --null -T <list> -czf <archive>`. Don't pipe the list
   through `xargs`: it can run `tar` several times, each run overwriting the
   archive, and the result opens cleanly with files missing.
   If its HEAD is detached and holds commits on no remote branch
   (`git rev-list HEAD --not --remotes`), create a branch at HEAD first
   (`git branch backup/<worktree> HEAD`); a commit no branch reaches is lost
   to garbage collection. Check that the patch matches the worktree's changes
   (`git -C <worktree> apply --check --reverse <patch>`; a forward check fails
   there because the changes are already applied) and that the archive lists exactly the files in `<list>`
   (`tar -tzf <archive> | sort` against `tr '\0' '\n' < <list> | sort`). Then
   run `git worktree remove`, adding `--force` only after those checks; branches
   and their commits stay. Start with at least 50 GB free. Reviewer and Merger
   source snapshots grow too: 70 GB on that run. `orch.py snapclean` lists
   them, and `snapclean --apply` deletes those of merged or closed PRs.

9. **Find the companion skills.** Run `orch.py skills` (it needs no `--dir`). It prints the absolute
   path of each companion skill's `SKILL.md` (`cng-plan`, `cng-implement`,
   `cng-review-pr`, `cng-merge`) and stops with the install command if one is
   missing. Workers run in worktrees of the target repository, so install them
   globally (`npx skills add ... -g`).
10. **Ask the user to accept the risks, and wait for the answer.** This is the
    one step that waits for the user (the exception in "Nothing waits for the
    user" in `SKILL.md`). Only the user can accept running agents as themselves
    without prompts, so never set these keys yourself, even when the defaults
    elsewhere say to take a sane one.

    Ask one question, in your reply, not with `ask_user` or `AskUserQuestion`,
    and end your turn until the user answers. Ask it together with the results
    of steps 1 to 9, before any session starts; if you must ask for the parents
    and the epic, ask this in the same message, so the user answers once. Give
    each key one plain reason. Drop the second key when
    `gh repo view <repo> --json visibility` says private, the fourth unless
    sessions run on Claude Code in `bypassPermissions` mode, the fifth unless
    the scripted merge runs (`merge.enabled`), and the tenth under Codex:

    ```text
    Before I start anything, I need these answers. I won't set them myself.

    1. allow_unattended_workers (yes/no): each worker runs with no permission
       prompts, in a worktree of <repo>, as your gh login. It can run any
       command, push branches and comment as you. With "no", nothing starts.
       <Under Codex, when the repository has a .codex folder: "Its own Codex
       hooks run too, without the review Codex would ask you for.">
    2. allow_public_repo (yes/no): <repo> is public, so anyone can comment on
       the run's PRs and issues, and the agents read those comments. The run
       acts only on comments from accounts that can push, but the text still
       reaches the agents.
    3. copy_files (default: none): files copied from your checkout into every
       worktree, such as .env. Each worker then holds its own copy of those
       secrets. <What you found, e.g. "the dev server reads .env; without it,
       the database tests fail".>
    4. allow_unchecked_removals (yes/no, default no): even with no permission
       prompts, Claude Code asks a person before a delete it can't rule out
       as dangerous, and before any shell command it can't fully parse. Nobody
       watches the workers, so it denies the command after two minutes and the
       worker loses that step. With "yes", every session starts with
       CLAUDE_CODE_EVEN_MORE_DANGEROUSLY_SKIP_PERMISSIONS=1 and runs those
       commands unasked, as Copilot's --allow-all does; a mistaken
       rm -rf "$UNSET"/ would run too. With "no", a delete a worker needs goes
       on your checklist instead.
    5. allow_merge_without_ci (yes/no, default no): each PR now runs CI just
       before it merges, and again after every rebase or fix. With "yes", once
       a PR's worker is done and its review passes, I run <commands> on the
       PR's head merged with main, in a fresh worktree on this machine. The
       PR merges when those pass and its review still passes. No CI runs on the PR. A local run misses
       what only CI has: <e.g. "the Linux runner and the Postgres service">,
       and secrets CI holds that this machine doesn't. PRs that change CI
       itself (<ci_paths>) still run CI. <Either "main's CI runs after each
       merge, and if it fails, every PR goes back to CI until it passes" or
       "nothing runs CI on main, so nothing checks main after these merges".>
       <Only when main's rules require `CI gate`: "GitHub blocks these merges
       until you remove that requirement. I won't change the rules or merge
       with --admin.">
       With "yes", also: how many runs at once (default 1, I suggest <n>)?
       Each run is a full install and test suite on this machine, so more at
       once merges faster but loads it harder. A PR that changes only text
       (<the text_files list, e.g. ".md, .rst, .adoc and LICENSE files">) runs
       no command and takes no slot. <When the repository has files no test
       reads, such as a prototype or image folder: "Should a PR that changes
       only <paths> run no command either? A scoped command that covers one
       still runs.">  <When you scope commands to paths: "<cmd> runs only for
       <paths>; a file no scoped command covers runs every command.">  A
       failed command reruns once; a pass then merges and goes
       in the backlog as a flaky check. Before the run ends, every command runs
       once on main.
    6. multiplexer adapter (yes/no), only when you wrote one: I wrote an
       adapter for <name> at <run folder>/mux/<name>.py, and it passed the
       probe. It is code that types into your terminals.
    7. dashboard (with the loop / on demand, default on demand), only with
       events: true: a read-only page on this machine that shows the run's
       progress, plan, workers and PRs. "With the loop" serves it at a
       private address for the whole run, and I'll give you the address.
       "On demand" serves nothing until you run the command I put at the end
       of every progress report.
    8. follow-ups beyond the goal (goal only / goal and product improvements /
       everything, default goal only): workers and reviews sort each
       follow-up as blocks-goal, improves-product or tooling-nit. By default
       only blocks-goal ones become work, for at most two rounds; the rest go
       in one backlog <"issue" on a private repository; "file in the run
       folder" on a public one, or "issue" if you say so> for you to pick from.
    9. budget (US dollars, default none): I pause for your go-ahead at 50%,
       80% and 100% of it, and nothing new starts until you answer. Every
       report shows the spend so far, the estimated cost to finish and the
       finish time. <Under Claude Code or Codex: "I count dollars from the token prices
       per model; I'll use <prices> unless you give others.">
   10. a Manager (yes/no, default yes): one more session that does no
       ticket work. Every 10 minutes it checks that
       nothing waits unnoticed, and that each thing that needs someone reached
       them: a worker, me, or you. It may run only its own commands. It keeps
       the questions I ask you, so you can open its tab, ask it what waits for
       you, and answer there; I treat an answer it passes on as yours for
       ordinary choices, and confirm anything that opens a gate here. It costs
       one short turn every 10 minutes.
    ```

    Write the keys exactly as the user answers: `"allow_unattended_workers":
    true`, `"allow_public_repo": true`, `"allow_unchecked_removals": true` and
    `"allow_merge_without_ci": true` only for a yes, and only the files the user
    names in `copy_files`. With a yes to the fifth, write the commands as
    `merge.verify_commands`, a list run in order, exactly as the user confirmed
    or changed them. Start that list with the install step CI runs, such as
    `npm ci`, because the worktree starts empty. Write the number of runs at
    once as `merge.verify_slots`, or leave it out for 1. Suggest that number
    from step 7's `orch.py machine` reading. Don't suggest more than the run's
    `heavy_slots`, because each run holds one of them. Write the paths the user
    agreed run no test as `merge.no_test_paths`, and leave it out otherwise.
    For a yes to the adapter, write `multiplexer`
    and `multiplexer_sha256` (the digest `mux check` printed). Record the answer with `orch.py decide`, naming
    the user as who decided. An answer covers this run folder: a resumed run
    whose decisions already record it doesn't ask again. If a start later
    fails with `UNATTENDED_NOT_ALLOWED` or `PUBLIC_REPO`, start nothing more and
    ask again.

    The eighth: write `"followups": {"queue": ["blocks-goal"]}` for goal only,
    `["blocks-goal", "improves-product"]`, or all three classes for
    everything; on a public repository add `"backlog_issue": true` only if the
    user asks for the issue. The ninth: write `"budget": {"usd": <n>}`, and
    under Claude Code or Codex `usage.usd_per_mtok` with the prices you named. Both go
    in with `orch.py set` and are recorded with `decide`. Neither carries a
    risk, so each may default (goal only; no budget), and neither makes the run
    wait on its own: say the default in your first report. With no budget,
    every report still shows the spend and the cost to finish, and says no
    budget is set.

    The tenth: for yes (or no answer), write `orch.py set manager '{"enabled": true}'`, record it with `decide`,
    and start it with `orch.py roles start manager`, which writes its brief and its one command
    (`<run folder>/bin/manager`) itself. For no, start nothing.

    The seventh carries no risk, so unlike the others it may default, and it
    never makes the run wait on its own. For "with the loop", write
    `"dashboard": {"serve": "loop"}`. Otherwise write
    `"dashboard": {"serve": "on-demand"}`, or leave the key out, which means on
    demand. An unanswered seventh, or a resumed run whose
    step 10 was answered without it, is on demand: say so in your first report.
    Without `events`, nothing serves the page for the whole run, so don't ask;
    the run is on demand. On demand, `orch.py progress` ends with the command
    that serves the page. Give it to the user as it is, to run in a terminal of
    their own. Never run it yourself, not even in the background: the user chose
    on demand, so nothing listens until they start it. An answer that comes later
    goes in with `orch.py set dashboard.serve loop`; the loop starts serving
    after its next round.

Then report what you found and the defaults you took, and start the workers.

## With Jira and Bitbucket

Nothing on this run calls `gh`, and a `gh` call fails on purpose. These replace
the `gh` reads in steps 1 to 3; the other steps stay, and so does step 10's one
question.

- **Bitbucket (step 2).** Run `orch.py bb-smoke`. It writes nothing, and prints
  the account, the open PRs, the statuses on main's head, and the merge queue.
  The account must be `bitbucket.run_account`. With `merge.enabled`, the queue
  must read `ACTIVE`: on a branch whose queue isn't, the merge call merges at
  once. Check that `bitbucket.required_status_keys` names the keys CI reports on a
  PR's head; main's head also carries the queue's own key, which no PR has.
- **Jira.** Check that the Atlassian MCP server is signed in: read the epic with
  it from this session. Every Jira read and write goes through it, and workers
  get it from the repository's `.mcp.json` (list that in `copy_files`).
- **The work (step 3).** Run `orch.py jira-jql` with no flag, search it and save
  every page as `references/tick.md` says under "With Jira and Bitbucket", and run
  a full `orch.py jira-import <pages>...`. Then run `orch.py tick --dry-run`: it
  names the items it would start, by key, from that snapshot alone.
- **Step 10.** Ask the same question. Drop the second key when the Bitbucket
  repository is private, and the fifth: `allow_merge_without_ci` is refused on
  Bitbucket.
