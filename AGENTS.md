# Working in canga-skills

This repository publishes Agent Skills, installed with `npx skills add
macromania/canga-skills`. Each skill is a folder an agent loads; everything else
here exists to check, grade or explain those folders.

## Layout

| Path | What lives there |
|---|---|
| `skills/<name>/` | One skill: `SKILL.md` (for agents), `README.md` (for people on GitHub), `LICENSE.txt`, `agents/openai.yaml` (Codex's invocation policy), optional `references/`, `scripts/`, `assets/` |
| `evals/<name>/` | The skill's waza eval: `eval.yaml`, `tasks/*.yaml`, fixtures, `graders/`, and published `results/` |
| `scripts/` | Repo tooling: `check_skills.py`, `leak_scan.py`, `install-waza.sh`, and the eval runner in `scripts/evals/` |
| `tests/` | Unit tests for `scripts/` and the skills' scripts |
| `dashboard/` | Source of `cng-orchestrate`'s run dashboard (Vite, Preact, TypeScript). `make dashboard` builds it into `skills/cng-orchestrate/assets/dashboard/`, which is committed so an install needs no Node |
| `PRODUCT.md`, `.impeccable/` | Product and design context for the dashboard, kept by the impeccable design skill |
| `skills.sh.json` | How [skills.sh](https://skills.sh/macromania/canga-skills) groups the skills on the repository page; every skill sits in exactly one group |

Everything in a skill folder is copied to every person who installs it. Tests,
fixtures and eval files never go there; `check_skills.py` enforces this.

## Rules for a skill

- **Name.** The folder name equals the frontmatter `name`: `cng-` plus an action
  verb, `[a-z0-9-]`, at most 64 characters. Names are a contract. The
  orchestration skills find their companions by name, so do not rename one
  without updating every reference.
- **Description.** At most 1,024 characters, in this shape:
  `<what it does>. USE FOR: <when>. DO NOT USE FOR: <near misses, naming the
  skill to use instead>.`
- **Frontmatter.**
  - Use only `name`, `description`, `license`, `allowed-tools`, `metadata` and
    `compatibility`.
  - Workflow skills also carry `disable-model-invocation: true` and
    `user-invocable: true`. The open spec does not define these two keys, but
    they keep a planning, committing or merging workflow from starting on its
    own. Do not delete them to quiet a validator, and write a literal `true`,
    never `"true"`.
  - Codex ignores both keys. A skill that sets `disable-model-invocation: true`
    also carries `agents/openai.yaml`, which sets Codex's own
    `allow_implicit_invocation: false`. Every copy is identical: Codex drops a
    file it can't fully read, and then allows the skill to start.
  - Do not add `compatibility`: waza and the spec disagree about its type.
- **Body.** Under 500 lines and about 5,000 tokens. Move detail into
  `references/` and say in `SKILL.md` when to read each file.
- **README.** Every skill has one, with these sections:
  1. what it does;
  2. when to use it and when not;
  3. install;
  4. use;
  5. what it needs;
  6. what's in the folder;
  7. eval status;
  8. known limits.

  Write it for a person who found the folder on GitHub.
- **License.** The repository is MIT licensed (`LICENSE`). An install copies
  only the skill folder, so every skill carries `LICENSE.txt`, a byte-identical
  copy of `LICENSE`, and says `license: MIT` in its frontmatter. Copy `LICENSE`
  again after changing it.
- **Reviews.** Skills that run reviews carry `references/review-briefs.md`. All
  copies are byte-identical. Edit one, then copy it to the others.
- **Eval.** Every skill has `evals/<name>/eval.yaml`, and its `skill:` equals the name.

`make check` runs `scripts/check_skills.py`, which enforces these rules, plus
`waza check` as an advisory and the leak scan.

## The dashboard

Change the page in `dashboard/src`, then run `make dashboard` and commit the
rebuilt `skills/cng-orchestrate/assets/dashboard/` with the source. CI builds it
again and fails when the two differ. The snapshot it reads is built by `orch.py`
(`build_snapshot`); `dashboard/src/types.ts` mirrors its shape, so change both
together.

## Private data

This repository is public. Never commit:

- private product, company or person names;
- home-directory paths;
- tokens;
- internal hostnames;
- details of incidents from other projects.

`make check` runs `scripts/leak_scan.py --history`. It scans every file and
every commit message:

- **Generic patterns** live in the script.
- **Private patterns** live in `.leak-patterns`, which is gitignored, and, in
  CI, in the `LEAK_PATTERNS` repository secret.
- **`scripts/leak-allow.txt`** lists what is fine, such as this repository's own
  install line.

Findings print as file and line, never the matched text.

## Plans

Never write plans into this repository unless the owner asks. Keep them in the
session folder (the Claude Code scratchpad, or the Copilot session's `files/`).

## Evals

Evals run only on the owner's machine. CI never runs them and holds no model
credentials.

Run them through the owner's own harness shortcuts:

    make eval SKILL=cng-implement HARNESS=cld     # Claude Code: the zsh alias `cld`
    make eval SKILL=cng-implement HARNESS=msc     # Copilot CLI: the zsh alias `msc`
    make eval SKILL=cng-implement HARNESS=cdx     # Codex CLI: the zsh alias `cdx`
    make baseline SKILL=cng-implement HARNESS=cld # the same tasks with no skill installed
    make publish SKILL=cng-implement HARNESS=cld  # run, then write sanitized results to evals/<name>/results/

`scripts/evals/run.py` runs the harness headlessly. For each task it:

1. copies the fixture into a temporary git repository with a local `origin`;
2. installs the skill;
3. stubs `gh`, and every other command in the eval's `command_mocks`, on the
   agent's `PATH`;
4. turns off MCP servers that can reach GitHub, and drops the terminal
   multiplexer's variables and those of an agent session you start it from, so
   the agent can't tell where you run it
   (under Codex, every MCP server, app, plugin, hook and memory is off);
5. turns the JSON event stream into waza's results format;
6. scores it with `waza grade`.

It stops before the first trial when Claude Code would load your user-level
install of the skill (`~/.claude/skills`) and that copy differs from the
checkout, because Claude Code ranks it above the workspace copy. A baseline
stops when any user-level copy exists. Update or remove that install, and run
again.

Codex lists the user-level copy beside the workspace one, so for `cdx` the runner
switches it off for the run and never stops for it. Codex's shell must not be a
login shell there: one rebuilds `PATH` and finds the real `gh`.

Waza can drive only its own Copilot runtime, so this runner is how every harness
gets the same graders. The script's docstring has the details.

When writing an eval:

- Keep task files strictly waza-valid (waza rejects unknown keys).
  - `context_dir` is the fixture, relative to the repository root.
  - Runner-only settings go under `inputs.context`.
- Program graders run from the repository root, so start them with
  `cd "$WAZA_WORKSPACE_DIR"` or pass that path to a script. Mocked `gh` calls
  are in `$WAZA_GRADING_CONTEXT` under `command_invocations`.
- Prefer deterministic graders (program, file, text, tool_constraint) to LLM
  judges.
- Regenerate the `gh` mock block with `scripts/evals/gen_gh_mocks.py` when call
  shapes change.

Results under `evals/<name>/results/` are published for research and reference.
Raw transcripts stay in the gitignored `results/raw/`.

## Improving a skill

1. Change `SKILL.md` on a branch.
2. Run `make publish SKILL=<name> HARNESS=cld` and `HARNESS=msc`, and `HARNESS=cdx`
   where the skill supports Codex.
3. Compare with the previous results folder.
4. Keep the change only if no task regresses.

`make improve SKILL=<name>` runs one `waza dev` round on the description.

## Commits

One purpose per commit, with only the intended files staged. Run `make check
test preflight` before pushing.
