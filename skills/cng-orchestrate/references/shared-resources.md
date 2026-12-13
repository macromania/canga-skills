# Shared resources

Ports, heavy runs, memory, budgets and the other things workers share.

Paths are relative to the `cng-orchestrate` skill folder.

## Shared resources

- **Fixed ports.** Serialize every server on a fixed port with one lock per port
  group, for example
  `lockf -k -t 10800 /tmp/<repo>-<group>.lock <command>` (on Linux,
  `flock -w 10800 /tmp/<repo>-<group>.lock <command>`), or give each worker a
  port block (`port_blocks`). Without the lock, a worker tests another
  worktree's server and gets a confident wrong answer.
- **Heavy runs.** `heavy_slots` gives each worker one of a few lock files, so only
  that many builds and browser suites run at once on the machine. Take the count,
  and `max_active`, from `orch.py time-tests` in preflight: it times one test run
  and fits both to the cores and memory that run used. An overloaded machine
  fails tests that pass alone, and each false failure costs a round of work. A session switch
  (`fresh-session`, `switch-model`, the review loop's fresh session) waits while a
  process in the worker's worktree holds or waits for its lock file.
- **Shared database.** Only the main checkout runs Compose, seeds, and
  migrations, unless the repository says otherwise.
- **A worker that dies of memory.** A Copilot process that runs out of JavaScript heap aborts and
  leaves a `copilot-*.ips` report in `~/Library/Logs/DiagnosticReports` whose faulting frame is
  `node::OOMErrorHandler`. If its session log is very large (one reached 263 MB), restart it with
  `orch.py fresh-session <n>`; otherwise raise the heap with `worker_env`. The report and the heap setting
  are Copilot's, which runs on Node. A Claude Code worker whose session log grows very large can still
  start clean with `fresh-session`.
- **Memory.** Count the Copilot and Claude Code processes already running before you set the cap.
  Each worker is one such process plus whatever builds and browsers it starts.
  If the 15-minute load average stays above 30 for two ticks, memory pressure
  warns, or swap is in use, lower the cap and record that with `decide`.
- **Budgets.** The tick reads the Actions spend, the run's AI credits (one credit
  is one US cent; under Claude Code, its tokens), and free disk. When Actions is blocked, nothing merges; never
  change billing or bypass `CI gate`, and keep the workers going locally. The
  run's spend budget (`budget.usd`, asked in preflight) pauses everything new at
  50%, 80% and 100% until the user says go on (`BUDGET_PAUSE`); once it's spent,
  running workers stop at a safe point, and only a larger budget starts them again.
- **Your session.** The schedule lives in the orchestrator's session. If that
  session dies, the workers keep going; run `tick` again from a new session and
  it picks up from `state.json`.
- **The Reviewers and Merger.** The tick watches them: a stopped one restarts
  with its session, and a stalled one gets a nudge. If a PR still waits an hour
  for a review or a merge, read the session's screen and give it the next step.
