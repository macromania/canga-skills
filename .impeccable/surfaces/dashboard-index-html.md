---
version: 1
slug: "dashboard-index-html"
primary_target: "dashboard/index.html"
related_targets: []
---

# Run dashboard (cng-orchestrate)

**Scope:** the single page `orch.py` serves on 127.0.0.1 while a run's loop runs. **Mode:** Operate.

**Audience and job:** the person who started the run. The tab stays open for hours or days: they glance every few minutes and look deeper when something needs them. The page answers four questions, in this order: how far along is the run and when will it finish; what is waiting on me; what is each worker, Reviewer and merge doing; what has it cost.

**Content:** `snapshot.json`, which the loop rewrites every round. It holds run identity, loop health, the seven progress numbers, stories, workers, PR stages, agents, spend by model, machine readings, the lines that need the orchestrator, recent activity, and history samples for charts.

**Constraints:**
- Read-only: there are no actions, and the theme switch is the only control that changes anything, the page's own look.
- Titles and notes come from GitHub, so they are untrusted and rendered as text.
- Ships prebuilt inside the skill folder.
- Keyboard reachable.
- Honours reduced motion.

**Memorable moment:** switching the theme with the same numbers in place, and seeing five whole worlds read one run.

**Unresolved:** none. A finish time leaves out held stories, and says so wherever it appears.

## Direction contract

THESIS: One run, five lenses. Every theme opens on the run's progress and finish time. What this refuses is the category default, a generic admin grid that leaves the numbers under tables.

OWN-WORLD: All five share one shell: a top bar with the run, the loop's pulse, and the theme switch.
- Executive: cool paper white, cobalt ink, large light tabular numerals, and a burn-up chart projected to the finish.
- Gamified: JRPG night-blue menu windows, a gold XP bar segmented per story, rounded heavy type.
- SaaS admin: gray ground, white panels, an indigo accent and a side rail.
- Matrix: black, phosphor green, monospace, and code rain whose density follows how many workers are active.
- Intelligence: a navy-black situation room in amber and red, with classification bands and a link-analysis graph of stories, PRs and dependencies.

STORY: The person reads progress and the finish time first, then what needs them, then each worker, PR stage and Reviewer. They understand the run without opening a terminal tab, and they act in the orchestrator, never here.

FIRST VIEWPORT: A top bar with the run name, epic and repo, the loop's status and time since the last round, and the theme switch. Directly under it sits the progress band: stories, remaining, in progress, PRs merged, PRs in review, AI spend and ETA. Each theme lays the band out in its own form, with its signature move beside it: the burn-up chart, the XP bar, pipeline counts, code rain, or the link graph. A strip of waiting lines follows only when lines wait. There is no primary action.

FORM: Five dashboard types the user pinned, all on one shared shell. seed: none (pinned).
- The worlds, in the user's words: "Id like the user choose a theme of available dashboard types for the same data, executive, gamified, saas admin, matrix, intelligence".
- The first-surface experience, which the user confirmed: the first view answers "How far along is it, and when will it finish?"
- The figures, in the user's words: "total stories, remaining stories, in progress, total prs merged, prs in review, total ai spend and eta to finish as table".

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
