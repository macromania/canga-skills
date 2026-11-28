# ExecPlans

ExecPlans are living design documents that guide coding agents through complex, multi-step work. They are the system of record for an in-progress feature or refactor. An ExecPlan lives outside the repository unless the user asks otherwise (see "Where the plan lives"). Treat the reader as a complete beginner: they have only the current working tree and the single ExecPlan file you provide. There is no memory of prior plans and no external context.

When authoring an ExecPlan, follow this file _to the letter_. If it is not in your context, refresh your memory by reading it in full before starting. Be thorough in reading (and re-reading) source material to produce an accurate specification. Start from the skeleton and flesh it out as you do your research.

## When to Use an ExecPlan

Use an ExecPlan when the work involves:

- Changes that cut across several layers or components (a full vertical slice).
- Significant unknowns requiring research or prototyping before implementation.
- Multi-hour implementation that benefits from checkpointing progress.
- Changes to shared infrastructure, such as common libraries, deployment, or database migrations.
- New modules or features that touch architecture boundaries.

Do NOT use an ExecPlan for:

- Single-file bug fixes, typo corrections, or config changes.
- A straightforward addition that follows an existing pattern in one place.
- Simple UI component changes within a single route.

## Three Modes of Operation

### Authoring an ExecPlan

When creating a new plan, follow the skeleton below to the letter. Be thorough in reading source material: read the repository's `AGENTS.md`, `CLAUDE.md`, README, and any contributor or architecture guide they point to, and cite only paths you have actually read. Start from the skeleton and flesh it out as you research.

Implementing a plan is a separate workflow (the `cng-implement` skill). Authoring never edits product code, commits, or pushes.

### Discussing an ExecPlan

When revising a plan based on feedback, record every decision in the `Decision Log` with rationale. Plans are living documents — it must always be possible to restart from _only_ the ExecPlan and no other work.

### Researching a Design

When a design has challenging requirements or significant unknowns, use milestones to implement proof of concepts, "toy implementations", and spikes that allow validating whether the proposal is feasible. Read the source code of libraries by finding or acquiring them, research deeply, and include prototypes to guide a fuller implementation.

## Non-Negotiable Requirements

- Every ExecPlan must be fully self-contained. Self-contained means that in its current form it contains all knowledge and instructions needed for a novice to succeed. No references to "as defined previously" or "see the architecture doc" — embed the needed explanation directly.
- Every ExecPlan is a living document. Contributors are required to revise it as progress is made, as discoveries occur, and as design decisions are finalized. Each revision must remain fully self-contained.
- Every ExecPlan must enable a complete novice to implement the feature end-to-end without prior knowledge of this repo.
- Every ExecPlan must produce a demonstrably working behavior, not merely code changes to "meet a definition". Phrase acceptance as observable behavior with specific inputs and outputs.
- Every ExecPlan must define every term of art in plain language or not use it. If you mention "VSA", "MAF", or "ThreeTierResponse", define what it means in this repository.
- Every ExecPlan must stay in sync with the issue it implements, when there is one. If the repository tracks work in GitHub issues, put the issue number (`#12`) next to the progress item it covers, and close the issue through the PR that lands the work. Do not open issues unprompted: propose the finding, get approval, then file it, following the repository's own tracking conventions.

Purpose and intent come first. Begin by explaining, in a few sentences, why the work matters from a user's perspective: what someone can do after this change that they could not do before, and how to see it working. Then guide the reader through the exact steps to achieve that outcome, including what to edit, what to run, and what they should observe.

The agent executing your plan can list files, read files, search, run the project, and run tests. It does not know any prior context and cannot infer what you meant from earlier milestones. Repeat any assumption you rely on. Do not point to external blogs or docs; if knowledge is required, embed it in the plan itself in your own words. If an ExecPlan builds upon a prior ExecPlan that the reader can open, incorporate it by reference. If the reader cannot reach it, you must include all relevant context from that plan.

## Format Rules

Each ExecPlan is a single Markdown document. When presenting an ExecPlan in a chat response or code review comment, wrap it in a single fenced code block labeled `md` that begins and ends with triple backticks. Do not nest additional triple-backtick code fences inside; when you need to show commands, transcripts, diffs, or code, present them as indented blocks (four spaces) within that single fence. When writing an ExecPlan to a `.md` file where the content of the file is only the single ExecPlan, omit the triple backticks.

Write in plain prose. Prefer sentences over lists. Avoid checklists, tables, and long enumerations unless brevity would obscure meaning. Checklists are permitted only in the `Progress` section, where they are mandatory. Narrative sections must remain prose-first. For how the prose itself should read, follow the repository's writing guide if it has one. Otherwise use plain words, short sentences, the active voice, and no jargon you have not defined.

Use two newlines after every heading. Use `#`, `##`, and so on for section hierarchy, and correct syntax for ordered and unordered lists.

## Guidelines

Self-containment and plain language are paramount. If you introduce a phrase that is not ordinary English ("daemon", "middleware", "RPC gateway", "filter graph"), define it immediately and remind the reader how it manifests in this repository — for example, by naming the files or commands where it appears. Do not say "as defined previously" or "according to the architecture doc." Include the needed explanation here, even if you repeat yourself.

Avoid common failure modes. Do not rely on undefined jargon. Do not describe "the letter of a feature" so narrowly that the resulting code compiles but does nothing meaningful. Do not outsource key decisions to the reader. When ambiguity exists, resolve it in the plan itself and explain why you chose that path. Err on the side of over-explaining user-visible effects and under-specifying incidental implementation details.

Anchor the plan with observable outcomes. State what the user can do after implementation, the commands to run, and the outputs they should see. Acceptance should be phrased as behavior a human can verify ("after starting the server, navigating to `http://localhost:8000/health` returns HTTP 200 with body OK") rather than internal attributes ("added a HealthCheck model"). If a change is internal, explain how its impact can still be demonstrated — for example, by running tests that fail before and pass after, and by showing a scenario that uses the new behavior.

Specify repository context explicitly. Name files with full repository-relative paths, name functions and modules precisely, and describe where new files should be created. If touching multiple areas, include a short orientation paragraph that explains how those parts fit together so a novice can navigate confidently. When running commands, show the working directory and exact command line. When outcomes depend on environment, state the assumptions and provide alternatives when reasonable.

Be idempotent and safe. Write the steps so they can be run multiple times without causing damage or drift. If a step can fail halfway, include how to retry or adapt. If a migration or destructive operation is necessary, spell out backups or safe fallbacks. Prefer additive, testable changes that can be validated as you go.

Validation is not optional. Include instructions to run tests, to start the system if applicable, and to observe it doing something useful. Describe comprehensive testing for any new features or capabilities. Include expected outputs and error messages so a novice can tell success from failure. Where possible, show how to prove that the change is effective beyond compilation — for example, through a small end-to-end scenario, a CLI invocation, or an HTTP request/response transcript. State the exact test commands appropriate to the project's toolchain and how to interpret their results.

Capture evidence. When your steps produce terminal output, short diffs, or logs, include them inside the plan as indented examples. Keep them concise and focused on what proves success. If you need to include a patch, prefer file-scoped diffs or small excerpts that a reader can recreate by following your instructions rather than pasting large blobs.

## Milestones

Milestones are narrative, not bureaucracy. If you break the work into milestones, introduce each with a brief paragraph that describes the scope, what will exist at the end of the milestone that did not exist before, the commands to run, and the acceptance you expect to observe. Keep it readable as a story: goal, work, result, proof. Progress and milestones are distinct: milestones tell the story, progress tracks granular work. Both must exist. Never abbreviate a milestone merely for the sake of brevity; do not leave out details that could be crucial to a future implementation.

Each milestone must be independently verifiable and incrementally implement the overall goal of the execution plan.

## Prototyping and Parallel Implementations

It is acceptable — and often encouraged — to include explicit prototyping milestones when they de-risk a larger change. Examples: validating that a third-party API returns expected data shapes, testing that a Jinja prompt template produces correct structured output, or confirming that a database migration is reversible. Keep prototypes additive and testable. Clearly label the scope as "prototyping"; describe how to run and observe results; and state the criteria for promoting or discarding the prototype.

Prefer additive code changes followed by subtractions that keep tests passing. Parallel implementations (for example, keeping an adapter alongside an older path during a migration) are fine when they reduce risk or enable tests to continue passing during a large change. Describe how to validate both paths and how to retire one safely with tests. When working with multiple new libraries or feature areas, consider creating spikes that evaluate the feasibility of these features independently of one another, proving that the external library performs as expected and implements the features you need in isolation.

## Where the plan lives

Never write a plan into the repository unless the user asks for that. Choose the location in this order:

1. A location the user names.
2. A plans location the repository's `AGENTS.md` or `CLAUDE.md` names.
3. The current session's own folder: under Claude Code, the session scratchpad directory the harness gives you; under Copilot CLI, the session's files folder (`~/.copilot/session-state/<session-id>/files/`).
4. If the harness gives no session folder, `~/plans/<repository-name>/`.

Inside that base, give each plan its own folder named with a descriptive kebab-case slug, and call the file `execplan.md`:

    <base>/plans/onboarding-preferences/execplan.md
    <base>/plans/async-db-sessions/execplan.md

Always report the plan's full absolute path. A Claude Code scratchpad sits under a temporary directory that a reboot can clear; say so when you report a path there, so the user can move a plan they want to keep.

Milestone ids and Decision Log codes stay in the plan; code and comments never cite them.

## ExecPlan Skeleton

Every ExecPlan must follow this structure. Copy it and fill in each section.

    # <Short, action-oriented description>

    This ExecPlan is a living document. The sections `Progress`, `Surprises & Discoveries`,
    `Decision Log`, and `Outcomes & Retrospective` must be kept up to date as work proceeds.

    Maintained in accordance with the ExecPlan format (cng-plan skill, references/execplan.md).

    ## Purpose / Big Picture

    Explain in a few sentences what someone gains after this change and how they can
    see it working. State the user-visible behavior you will enable. Begin with why
    the work matters from a user's perspective: what someone can do after this change
    that they could not do before.

    ## Progress

    Use a list with checkboxes to summarize granular steps. Every stopping point must
    be documented here, even if it requires splitting a partially completed task into
    two ("done" vs. "remaining"). This section must always reflect the actual current
    state of the work. Tag each item with its milestone and, where one exists, the
    GitHub issue it closes.

    - [x] (M1) (#12) (2026-03-25 14:00Z) Example completed step.
    - [ ] (M2) Example incomplete step.
    - [ ] (M2) Example partially completed step (completed: X; remaining: Y).

    Use timestamps to measure rates of progress.

    ## Surprises & Discoveries

    Document unexpected behaviors, bugs, optimizations, or insights discovered during
    implementation. Provide concise evidence.

    - Observation: …
      Evidence: …

    ## Decision Log

    Record every decision made while working on the plan in the format:

    - Decision: …
      Rationale: …
      Date/Author: …

    ## Outcomes & Retrospective

    Summarize outcomes, gaps, and lessons learned at major milestones or at completion.
    Compare the result against the original purpose.

    ## Context and Orientation

    Describe the current state relevant to this task as if the reader knows nothing.
    Name the key files and modules by full repository-relative path. Define any
    non-obvious term you will use. Do not refer to prior plans the reader cannot open.

    ## Plan of Work

    Describe, in prose, the sequence of edits and additions. For each edit, name the
    file and location (function, module) and what to insert or change. Keep it concrete
    and minimal.

    ## Concrete Steps

    State the exact commands to run and where to run them (working directory). When a
    command generates output, show a short expected transcript so the reader can compare.
    This section must be updated as work proceeds.

    ## Validation and Acceptance

    Describe how to start or exercise the system and what to observe. Phrase acceptance
    as behavior, with specific inputs and outputs. If tests are involved, say "run
    make test and expect all tests passing; the new test test_<name> fails before the
    change and passes after."

    ## Idempotence and Recovery

    If steps can be repeated safely, say so. If a step is risky (e.g., a database
    migration), provide a safe retry or rollback path. Keep the environment clean
    after completion.

    ## Artifacts and Notes

    Include the most important transcripts, diffs, or logs as indented examples.
    Keep them concise and focused on what proves success.

    ## Interfaces and Dependencies

    Be prescriptive. Name the libraries, modules, and services to use and why. Specify
    the types, interfaces, and function signatures that must exist at the end of the
    milestone. Prefer stable names and full import paths. E.g.:

    In app/menu/schemas.py, define:

        class ThreeTierResponse(BaseModel):
            low_cost: OptionTier
            cost_efficient: OptionTier
            most_convenient: OptionTier

## Maintaining Living Documents

ExecPlans must describe not just the what but the why for almost everything. As you make key design decisions, update the plan to record both the decision and the thinking behind it in the `Decision Log` section.

ExecPlans must contain and maintain a `Progress` section, a `Surprises & Discoveries` section, a `Decision Log`, and an `Outcomes & Retrospective` section. These are not optional.

When you discover optimizer behavior, performance tradeoffs, unexpected bugs, or unapply semantics that shaped your approach, capture those observations in `Surprises & Discoveries` with short evidence snippets (test output is ideal).

If you change course mid-implementation, document why in the `Decision Log` and reflect the implications in `Progress`. Plans are guides for the next contributor as much as checklists for you.

At completion of a major task or the full plan, write an `Outcomes & Retrospective` entry summarizing what was achieved, what remains, and lessons learned.

When you revise a plan, you must ensure your changes are comprehensively reflected across all sections — including the living document sections — and you must write a note at the bottom of the plan describing the change and the reason why.

## The Bar

If you follow the guidance above, a single, stateless agent — or a human novice — can read your ExecPlan from top to bottom and produce a working, observable result. That is the bar: SELF-CONTAINED, SELF-SUFFICIENT, NOVICE-GUIDING, OUTCOME-FOCUSED.
