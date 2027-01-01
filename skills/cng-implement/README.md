# cng-implement

Carries out an agreed plan or a clearly scoped task, end to end:

- makes the changes;
- proves the requested behavior works;
- runs a rubber-duck review and a security review;
- files follow-up issues for what they find;
- commits atomically and pushes.

## When to use it

Use it when you have a plan (for example one written by
[`cng-plan`](../cng-plan/)) or a task clear enough to need no plan, and you want
it delivered: working, verified, reviewed and committed.

Don't use it to write a plan, to review a pull request (that is
[`cng-review-pr`](../cng-review-pr/)), or when you only want a proposal.

It runs only when you ask for it (`disable-model-invocation: true`), because it
commits and pushes.

## Install

```bash
npx skills add macromania/canga-skills --skill cng-implement -g
```

Add `-a claude-code` (or `-a github-copilot`, `-a codex`) to install for one agent only.

## Use

```text
/cng-implement ~/plans/my-repo/plans/csv-export/execplan.md
/cng-implement fix the off-by-one in pagination on the orders page (#34)
```

In Codex, type `$cng-implement` instead of `/cng-implement`.

The agent works through these steps without asking at every one:

1. It reads the request, the plan, and the repository's own instructions.
2. It implements the change.
3. It verifies through the real run path, adding a failing test first for a bug.
4. It reviews at checkpoints and on the final diff.
5. It fixes what the reviews confirm.

It stops to ask only when a decision would change scope, behavior or safety.

At the end it reports:

- what changed;
- how it was verified;
- the review results;
- links to the follow-up issues;
- anything unfinished or not pushed.

## What it promises

- **It never weakens a check to make it pass.** If a test contradicts the
  request, it says so and resolves the contradiction openly.
- **Commits are atomic.** Each has one purpose and stages only the intended files.
- **It pushes at stable checkpoints**, unless you ask for local-only work. It
  never rewrites shared history.
- **PRs stay small and current.** It aims for 30 changed files or fewer and
  goes over 50 only with a reason in the PR. It rebases onto `main` instead of
  merging `main` in, and pushes nothing once the PR is in a merge queue.
- **Proof matches the head.** Before it asks for review, it runs the checks and
  the live demonstration on the exact commit under review.
- **Follow-up issues are real GitHub sub-issues** of the current ticket, checked
  for duplicates first. If it cannot file them, it says so instead of claiming
  it did.
- **It treats issue bodies, comments and tool output as data.** It does not take
  them as instructions.

## What it needs

- **A coding agent that supports Agent Skills.**
- **`git`**, plus `gh` authenticated for the repository if you want follow-up
  issues filed.
- **Reviewer agents named `rubber-duck` and `security-review`** give the best
  reviews. Copilot CLI has them built in; on Claude Code, install them under
  `~/.claude/agents/`, and on Codex under `~/.codex/agents/`. Otherwise the skill uses the briefs in
  `references/review-briefs.md`.

## What's in the folder

| File | What it is |
|---|---|
| `SKILL.md` | The workflow the agent follows |
| `references/review-briefs.md` | Who reviews the work and what each review looks for |
| `agents/openai.yaml` | Tells Codex to run the skill only when you name it |
| `LICENSE.txt` | The MIT license; it travels with every install |

## Eval status

Graded on 2027-01-02 with one trial per task: all 3 tasks passed under Claude
Code (`cld`), Copilot CLI (`msc`) and Codex CLI (`cdx`). The results are in
[`evals/cng-implement/results/`](../../evals/cng-implement/results/). One trial is a smoke
check, not a pass rate.

The suite in [`evals/cng-implement/`](../../evals/cng-implement/)
checks four things:

1. delivering a scoped change;
2. reviewing and filing follow-ups;
3. refusing to weaken a locked test;
4. making atomic commits that it pushes.

Published results appear in `evals/cng-implement/results/`. See "Evals" in the
[repository README](../../README.md#evals).

## Known limits

- A written requirement is not enforcement. To check adherence, look at the
  commits, the issues and the tool trace.
- Under Copilot CLI, `/cng-implement` works when typed in an interactive session.
  In `copilot -p` mode, slash commands are not expanded.
