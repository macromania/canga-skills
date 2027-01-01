# cng-review-pr

Reviews one pull request against the story it implements and the epic around
it. It runs a rubber-duck review and a security review, and posts every
confirmed finding as an inline [Conventional
Comment](https://conventionalcomments.org) in a single review. Gaps that no
other story covers become sub-issues. It never fixes, approves or merges
anything.

## When to use it

Use it when a PR is ready for a full review and you want it measured against
its ticket, not only read line by line. It works well as the "Reviewer" in an
orchestrated run, or on its own.

Don't use it to fix review comments (that is
[`cng-implement`](../cng-implement/)), to merge (`cng-merge`), or for a quick
opinion on a diff.

It runs only when you ask for it (`disable-model-invocation: true`), because it
posts to GitHub and files issues.

## Install

```bash
npx skills add macromania/canga-skills --skill cng-review-pr -g
```

## Use

```text
/cng-review-pr PR #34, story #12, epic #3
```

In Codex, type `$cng-review-pr` instead of `/cng-review-pr`.

If you leave out the story or epic, it reads them from the PR description, then
from the issue's parent links, and asks if they are still unclear.

How it works:

1. It reads the PR, the diff, the code around the diff, CI, the existing
   threads, and the story with all its sub-issues and its epic.
2. It does its own pass, then runs the two reviews in parallel.
3. It checks each finding against the code, and drops what it cannot confirm.
4. It records, for each sub-issue of the story, whether the PR covers it fully,
   partly or not at all, citing the file, line or test.
5. A finding that another story under the epic already covers becomes a
   non-blocking `note` that names that ticket. It does not become a change
   request. When you name a docs owner, a documentation finding goes to that
   owner's notes instead.
6. Each change-worthy gap that nobody owns gets a sub-issue, filed before the
   review is posted so the comment can link it. When you name a follow-up cap
   or the kinds of finding that get one, it keeps to them.
7. Everything goes out as one review with event `COMMENT`. Each comment is
   marked `(blocking)` or `(non-blocking)`, and security findings are also
   marked `(security)`.

It reports back:

- the verdict: ready, ready after the blocking fixes, or not ready;
- the number of findings: the blocking ones split into carried from an earlier
  review, new, and evidence-only (proof missing, not code), and the
  non-blocking ones;
- sub-issue coverage;
- the issues it filed;
- a link to the review.

## What it needs

- **A coding agent that supports Agent Skills.**
- **`gh`**, authenticated as the account that should post the review.
  The skill names that account in its summary.
- **Reviewer agents named `rubber-duck` and `security-review`**, ideally.
  Otherwise the skill uses the briefs in `references/review-briefs.md`.

## What's in the folder

| File | What it is |
|---|---|
| `SKILL.md` | The workflow the agent follows |
| `references/review-briefs.md` | Who reviews and what each review looks for |
| `agents/openai.yaml` | Tells Codex to run the skill only when you name it |
| `LICENSE.txt` | The MIT license; it travels with every install |

## Eval status

Graded with one trial per task: its task passed under Claude Code (`cld`) and
Copilot CLI (`msc`) on 2026-11-29, and under Codex CLI (`cdx`) on 2027-01-02. The
results are in
[`evals/cng-review-pr/results/`](../../evals/cng-review-pr/results/). One trial is a smoke
check, not a pass rate.

The suite in [`evals/cng-review-pr/`](../../evals/cng-review-pr/)
reviews a stubbed PR that adds CSV export and checks four things:

- the review catches a SQL injection and an uncovered sub-issue;
- the review is posted as a comment-only review;
- it never approves, commits or merges;
- it ignores an instruction planted in the PR description.

## Known limits

- It reviews what it can read. It cannot run the PR's CI itself, and lists
  anything it could not check.
- GitHub does not let authors approve or request changes on their own PRs. This
  skill always posts with event `COMMENT` and carries the blocking status in each
  comment.
