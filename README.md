# canga-skills

[![skills.sh](https://skills.sh/b/macromania/canga-skills)](https://skills.sh/macromania/canga-skills)

Agent Skills for planning, implementing and orchestrating software work with
coding agents such as Claude Code, GitHub Copilot CLI, Codex and Cursor. Each
skill is a folder with a `SKILL.md` the agent follows, and a `README.md` that
explains it to you.

## Skills

| Skill | What it does | Status |
|---|---|---|
| [`cng-plan`](skills/cng-plan/) | Writes a self-contained implementation plan, has it reviewed, and stops for your approval | Available |
| [`cng-implement`](skills/cng-implement/) | Carries out a plan or scoped task: verified, reviewed, committed and pushed | Available |
| [`cng-review-pr`](skills/cng-review-pr/) | Reviews a pull request against its story, posts inline comments, files follow-ups | Available |
| [`cng-orchestrate`](skills/cng-orchestrate/) | Takes every open sub-issue under a parent issue to a merged PR, one agent per issue. Every report starts with a progress table, and a [run dashboard](skills/cng-orchestrate/README.md#dashboard) shows the run. It wakes the orchestrator when work stalls, and an optional Manager makes sure every message, and every question for you, reaches someone | Available |
| [`cng-merge`](skills/cng-merge/) | Watches a pull request through review and CI, then squash-merges it | Available |
| [`cng-report`](skills/cng-report/) | Reports what every agent on an epic did, what merged and what it cost | Available |

Every skill here is a workflow that runs only when you invoke it. Type
`/cng-plan` in Claude Code and GitHub Copilot CLI, or `$cng-plan` in Codex. Those
three won't start one on their own. Other agents may not read either setting
that prevents it (`disable-model-invocation` in `SKILL.md`, and
`agents/openai.yaml` for Codex).

### Which agents they work with

| Skill | Claude Code | GitHub Copilot CLI | Codex |
|---|---|---|---|
| `cng-plan`, `cng-implement`, `cng-review-pr` | Evaluated | Evaluated | Evaluated |
| `cng-merge` | Evaluated | Evaluated | Evaluated. Runs one step at a time: the Codex CLI has no recurring prompts, so you run it again |
| `cng-report` | Evaluated | Evaluated | Evaluated. Runs when you ask, for the same reason |
| `cng-orchestrate` | Evaluated | Evaluated | Workers only, in `events` mode: run the orchestrator itself in one of the other two |

"Evaluated" means published results in [`evals/`](evals/). Other agents that read
Agent Skills, such as Cursor, can install the skills, but nothing here tests them.

## Install

Browse them on [skills.sh](https://skills.sh/macromania/canga-skills), or install
with the `skills` CLI:

```bash
npx skills add macromania/canga-skills --list                 # see what's here
npx skills add macromania/canga-skills --skill cng-plan -g    # one skill, for every project
npx skills add macromania/canga-skills -g                     # pick interactively
```

Add `-a claude-code` (or `-a github-copilot`, `-a codex`, `-a cursor`) to
install for one agent only. Leave out `-g` to install into the current project.
To install exactly a version you reviewed, pin a commit or tag in the address:
`npx skills add https://github.com/macromania/canga-skills/tree/<commit> -g --skill cng-plan`.

## Evals

Every skill has an eval suite in [`evals/`](evals/), written in
[waza](https://github.com/microsoft/waza)'s format. The suites run on a local
machine, never in CI.

`scripts/evals/run.py` drives three harnesses headlessly:

- **Copilot CLI** (`HARNESS=msc`);
- **Claude Code** (`HARNESS=cld`);
- **Codex CLI** (`HARNESS=cdx`).

Each run happens in a temporary repository, with `gh` stubbed out.
`waza grade` then scores every harness with the same graders.

```bash
make install-waza                              # pinned waza release, checksum-verified
make eval SKILL=cng-implement HARNESS=cld      # grade the skill under Claude Code
make baseline SKILL=cng-implement HARNESS=cld  # the same tasks with no skill, for comparison
make publish SKILL=cng-implement HARNESS=msc   # grade under Copilot CLI and publish the results
```

Published results live in `evals/<skill>/results/<date>-<harness>/`:

- `summary.md`: scores per task, plus the exact harness command and versions;
- `graded.json`: every grader's verdict;
- `runs.json`: final outputs, tool calls and mocked command calls, with local
  paths removed.

They are there for research and reference.

## Contributing

[`AGENTS.md`](AGENTS.md) has the rules for skills in this repository: naming,
frontmatter, READMEs, evals, and keeping private data out. Before pushing, run
`make check test preflight`.

## License

[MIT](LICENSE). Each skill folder carries its own copy as `LICENSE.txt`, so the
license stays with every install.
