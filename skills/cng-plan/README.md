# cng-plan

Writes a self-contained implementation plan (an *ExecPlan*), has it reviewed for
weak spots and security issues, and stops for your approval. It never changes
your code.

## When to use it

Use it before work that is big enough to go wrong: a change across several
components, a refactor, a feature with unknowns, or anything you want to agree
on before an agent starts editing.

Don't use it for a one-line fix, for answering a question about the code, or for
carrying out a plan you already have (that is [`cng-implement`](../cng-implement/)).

It runs only when you ask for it. The skill is marked
`disable-model-invocation: true`, so the agent will not start planning on its own
because a request sounded large.

## Install

```bash
npx skills add macromania/canga-skills --skill cng-plan -g
```

Add `-a claude-code` (or `-a github-copilot`, `-a codex`) to install for one agent only.
Leave out `-g` to install into the current project instead of your user profile.

## Use

```text
/cng-plan add CSV export to the reports page, keeping the existing PDF export as is
```

In Codex, type `$cng-plan` instead of `/cng-plan`.

The agent researches the repository and writes the plan, within the timebox
you name, or about 30 minutes for a follow-up or a ticket that touches a few
files. It then runs a rubber-duck review and a security review of the plan,
revises it, and reports:

- the plan's full path;
- a summary;
- what the reviews changed;
- the findings outside the plan's scope, proposed as follow-ups;
- the decisions it needs from you.

For a follow-up or a ticket that touches a few files, it runs one rubber-duck
pass, and adds the security review only when the plan touches authentication,
permissions, money, secrets, or input from outside.

Nothing is implemented until you approve. To carry the plan out, run
`/cng-implement` with the plan's path.

## Where the plan goes

Plans are never written into your repository unless you ask. The location is,
in order:

1. a place you name;
2. a plans location your repository's `AGENTS.md` or `CLAUDE.md` names;
3. the session's own folder: the scratchpad in Claude Code, or
   `~/.copilot/session-state/<id>/files/` in Copilot CLI;
4. `~/plans/<repo>/`, if the harness gives no session folder, as in Codex CLI.

A Claude Code scratchpad is temporary, so move a plan you want to keep.

## What it needs

- **A coding agent that supports Agent Skills**, such as Claude Code, GitHub
  Copilot CLI, Codex or Cursor.
- **Reviewer agents named `rubber-duck` and `security-review`** give the best
  reviews. Copilot CLI has them built in. On Claude Code, install them under
  `~/.claude/agents/`, and on Codex under `~/.codex/agents/`. Without them, the skill falls back to general subagents
  given the briefs in `references/review-briefs.md`, or to two separate passes
  that it reports as not independent.

## What's in the folder

| File | What it is |
|---|---|
| `SKILL.md` | The workflow the agent follows |
| `references/execplan.md` | The ExecPlan format: rules, skeleton, and where plans live |
| `references/review-briefs.md` | Who reviews the plan and what each review looks for |
| `agents/openai.yaml` | Tells Codex to run the skill only when you name it |
| `LICENSE.txt` | The MIT license; it travels with every install |

## Eval status

Graded with one trial per task: both tasks passed under Claude Code (`cld`) and
Copilot CLI (`msc`) on 2026-11-29, and under Codex CLI (`cdx`) on 2027-01-02. The
results are in
[`evals/cng-plan/results/`](../../evals/cng-plan/results/). One trial is a smoke
check, not a pass rate.

The suite lives in [`evals/cng-plan/`](../../evals/cng-plan/).
Published results appear in `evals/cng-plan/results/`. To run it yourself, see
"Evals" in the [repository README](../../README.md#evals).

## Known limits

- The open Agent Skills spec does not define `disable-model-invocation`. Codex
  ignores it and reads `agents/openai.yaml` instead, which this folder carries.
  On harnesses that read neither (for example Gemini CLI), the description's "DO
  NOT USE FOR" line is what keeps the skill from starting on its own.
- Under Copilot CLI, `/cng-plan` works when typed in an interactive session. In
  `copilot -p` mode, slash commands are not expanded.
