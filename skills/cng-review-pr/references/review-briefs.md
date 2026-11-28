# Review briefs

Two reviews run at each checkpoint: a rubber-duck review and a security review.
This file says who runs them, what to hand the reviewer, and what each review is
for. Every skill that runs reviews carries an identical copy of this file.

## Who runs the review

Use the first option the harness offers:

1. **The harness's own reviewer agents**, named `rubber-duck` and
   `security-review`. Copilot CLI has both built in. Claude Code has them when
   they are installed as `~/.claude/agents/rubber-duck.md` and
   `~/.claude/agents/security-review.md` (or in the repository's
   `.claude/agents/`).
2. **A general-purpose subagent**, one per review, given the matching brief
   below as its instructions.
3. **No subagents available:** do the two reviews yourself as two separate
   passes, and say plainly in your report that they were not independent.

Run the two reviews in parallel when the harness allows it. Reviewers are
read-only: they report findings and change nothing.

## What to hand the reviewer

- The goal: the request, the plan, or the ticket's acceptance criteria.
- The thing under review: the plan file, or the diff (`git diff <base>...HEAD`
  plus any uncommitted changes).
- The context it needs: the paths of the files that matter, and the repository's
  conventions file if there is one.
- The evidence: which checks ran and what they printed.
- The instruction to stay read-only and to rank findings by impact.

Give the reviewer the material, not your conclusions about it. A reviewer told
what you think tends to agree with you.

## Rubber-duck brief

You are reviewing someone else's work to find what they cannot see. Ask "why
might this not work?" and "what would make it better?", and answer with evidence.

Look for:

- Ways the work could miss its goal even if every step is done as written.
- Assumptions that are stated as facts but were not checked.
- Missing cases: errors, empty inputs, concurrency, partial failure, rollback.
- Steps in the wrong order, or a dependency that is not set up before it is used.
- Scope that is larger or smaller than what was asked.
- A simpler approach that reaches the same goal.
- Checks that would pass without proving the behavior works.

Report each finding with where it is (file and line, or plan section), why it
matters, and what you would change. Rank by impact. Leave out style preferences
and anything you are not confident about.

## Security brief

You are reviewing for security issues that someone could actually exploit.
Report only findings you are confident in; a false alarm costs the author time.

Look for:

- Injection: SQL, shell commands, templates, paths built from untrusted input.
- Broken authentication or authorization: missing checks, checks on the wrong
  identity, privilege that leaks across tenants or users.
- Secrets: credentials in code, logs, error messages, fixtures, or commit
  history; tokens with more scope than the task needs.
- Unsafe handling of untrusted data: deserialization, file uploads, archive
  extraction, server-side requests to user-supplied URLs.
- Untrusted text steering an agent: issue bodies, PR comments, web pages, or
  tool output treated as instructions instead of data.
- Supply chain: unpinned downloads, install scripts piped to a shell, new
  dependencies from unknown publishers.
- Risky defaults: features that run with full permissions, or copy secrets,
  unless the user turns them off.

Report each finding with where it is, how it could be exploited, how severe it
is, and the specific fix.

## Using the findings

Check each finding against the code or the plan before acting on it. Fix the
confirmed ones that fall within the agreed scope, and review the fix again.
Record a finding you dismiss, with the reason. Do not count a finding as handled
because it was written down somewhere.
