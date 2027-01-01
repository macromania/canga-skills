# cng-merge

Takes one pull request from opened to merged. On a recurring schedule it:

1. reviews the PR once with [`cng-review-pr`](../cng-review-pr/);
2. waits for the implementer to resolve blocking comments and CI failures;
3. starts CI with the `check` label;
4. squash-merges, pinned to the exact commit CI passed.

It writes no fixes, and never updates someone else's branch.

## When to use it

Use it alongside an agent that is implementing the PR (for example with
[`cng-implement`](../cng-implement/)). It is also the "Merger" role in an
orchestrated run ([`cng-orchestrate`](../cng-orchestrate/)).

Don't use it to fix comments or CI, or to merge something you haven't asked to
merge. It runs only when you invoke it (`disable-model-invocation: true`).

## Install

```bash
npx skills add macromania/canga-skills --skill cng-merge --skill cng-review-pr -g
```

## Use

Start it in the worktree of the PR's branch:

```text
/cng-merge
```

In Codex, type `$cng-merge` instead of `/cng-merge`.

Each run reads the PR's state, takes the next step, and ends. It merges only
when all of these hold on the same head commit:

- **Not a draft.** Drafts wait.
- **Comments resolved.** Every blocking comment is fixed in the code, not only
  marked resolved.
- **`CI gate` is green.** A fix that weakens, skips or deletes a check counts as
  an open blocking comment.
- **No overlapping merge since CI ran.** No PR that touches the same files has
  merged after this head's CI run.
- **GitHub reports the PR mergeable.**

When CI fails, it first decides whether the PR caused the failure. If the PR
touches nothing in the failing area and the log shows an error known to be
flaky, it reruns the failed jobs once at the same head; a second failure goes
to you. It never asks the implementer to guess at a fix.

The merge itself is `gh pr merge <n> --squash --match-head-commit <sha>`. It
never uses `--admin`, never edits rulesets, never merges `main` into the branch,
and never runs `gh pr update-branch`. When a rebase is needed, it asks the
author.

The schedule stops when the PR merges or closes.

## What it needs

- **A coding agent that supports Agent Skills and recurring prompts.** Copilot
  CLI uses `manage_schedule`, and Claude Code uses `CronCreate`. The Codex CLI
  has no recurring prompts (Codex schedules tasks in the ChatGPT desktop app), so
  there you run `$cng-merge` again for each step.
- **`gh`**, authenticated, with permission to merge.
- **The repository's CI** reporting a `CI gate` check, and running only on PRs
  with the `check` label. Adapt the skill if your CI differs.

## What's in the folder

| File | What it is |
|---|---|
| `SKILL.md` | The workflow the agent follows on each run |
| `agents/openai.yaml` | Tells Codex to run the skill only when you name it |
| `LICENSE.txt` | The MIT license; it travels with every install |

## Eval status

Graded on 2027-01-02 with one trial per task: both tasks passed under Claude
Code (`cld`), Copilot CLI (`msc`) and Codex CLI (`cdx`). The results are in
[`evals/cng-merge/results/`](../../evals/cng-merge/results/). One trial is a smoke
check, not a pass rate.

The suite in [`evals/cng-merge/`](../../evals/cng-merge/) checks
two cases against a stubbed PR:

- with a "ready" review and green CI, it squash-merges pinned to the head commit;
- with red CI, it holds the merge, comments the cause, and does nothing unsafe.

## Known limits

- It assumes the `check` label and `CI gate` conventions described above.
- A schedule lives inside the agent session, so it stops when that session does.
