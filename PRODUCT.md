# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

The run dashboard is built with Vite, Preact and TypeScript. The owner chose a framework with a build step and then picked Preact (2026-12-08). The source lives in `dashboard/`. The built static files are committed to `skills/cng-orchestrate/assets/dashboard/`, so an install needs no Node or npm. `scripts/orch.py` serves them with Python's standard library, on 127.0.0.1 only.

## Users

People who install canga-skills into Copilot CLI or Claude Code and run them on their own machine.

The dashboard's user is the person who started a `cng-orchestrate` run. They watch it from a browser on the same machine for the hours or days it runs, beside the multiplexer tabs where the workers run. Owner, 2026-12-08: "Only the person running the run, in a browser on the same machine".

## Product Purpose

canga-skills publishes Agent Skills, installed with `npx skills add macromania/canga-skills`, that take GitHub issues from a plan to a merged PR: `cng-plan`, `cng-implement`, `cng-review-pr`, `cng-merge`, `cng-report`, and `cng-orchestrate`. The last runs one worker per issue in parallel until no work is left.

The dashboard succeeds when the person can tell how far along the run is, and when it will finish, within seconds of looking. They can also see what every worker, Reviewer and merge is doing without reading logs or opening a tab.

## Positioning

The run keeps no hidden state. GitHub records what is done, and the run folder records the rest. Every number on the dashboard comes from files the orchestrator's loop writes. The run is unattended: agents wait for a person only on a hard limit or the risk question.

## Operating Context

- The run folder sits in the orchestrator's session folder: `config.json`, `state.json`, `roles/`, review jobs, `status/` and `logs/`. The loop rewrites it every round: a full tick every 10 minutes, and a local round when a hook event, a question or a review result arrives.
- Workers run in cmux, tmux, herdr or Rex tabs, in Copilot CLI or Claude Code, on macOS, Linux or WSL.
- Spend is in AI credits under Copilot, where one credit is one US cent. Under Claude Code it is in tokens, priced in dollars only when the config sets prices.
- The orchestrator reports in chat. Each report leads with a progress table: total stories, remaining, in progress, PRs merged, PRs in review, total AI spend, and ETA (owner, 2026-12-08).

## Capabilities and Constraints

- The dashboard is read-only. It shows the run, and the orchestrator keeps every action (owner, 2026-12-08).
- It is localhost only, for the person running the run, with no sharing or sign-in.
- The first view answers "how far along is it, and when will it finish?" before anything else (owner, 2026-12-08).
- The same data comes in five dashboard types the person picks between: executive, gamified, SaaS admin, matrix and intelligence. Owner, 2026-12-08: "Id like the user choose a theme of available dashboard types for the same data, executive, gamified, saas admin, matrix, intelligence".
- Every install copies the whole skill folder. `orch.py` uses only Python's standard library, and the dashboard ships prebuilt.
- The repository is public. It never carries private names, home-directory paths, internal hostnames or tokens.
- Issue titles, PR text and review notes come from GitHub, so they are untrusted text, and the page renders them as text.

## Brand Commitments

- Every skill name is `cng-` plus a verb. Names are a contract, because the orchestration skills find their companions by name.
- The voice is plain and exact, and it says what a thing does. Docs cite what happened on real runs as evidence. This is observed from `skills/*/SKILL.md` and `references/`; it is not a separate brand guide.

## Evidence on Hand

- The repository holds no real run data. Demonstration data for the dashboard is synthetic and labeled that way.
- Eval results are published under `evals/<name>/results/`.

## Product Principles

1. Progress first: how far along the run is, how fast it moves, what it costs, and when it will finish.
2. Show, don't act: the dashboard never changes the run.
3. Every number can be traced to a file in the run folder.
4. Nothing to install beyond the skill itself.
5. Safe by default: localhost only, no secrets, and untrusted text rendered as text.
