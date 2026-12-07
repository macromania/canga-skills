---
name: cng-plan
description: >-
  WORKFLOW SKILL, ON DEMAND ONLY - Produce a reviewed, approved ExecPlan for a
  piece of work, and stop there. Writing the plan is the whole job; implementing
  it is a separate, later decision.
  USE FOR: nothing automatically. Run only when the user types /cng-plan, names
  this skill, or asks in so many words for a plan.
  DO NOT USE FOR: any request the user has not pointed at this skill, executing a
  plan that already exists (use cng-implement), a one-line fix, answering a
  question about the code.
license: MIT
disable-model-invocation: true
user-invocable: true
metadata:
  version: "0.1.0"
---

# Plan

> **On demand only.** Do not start planning because a request sounded large.
> Start when the user types `/cng-plan`, names this skill, or asks for a plan.
> Anything else: say the skill is available and stop.

1. **Write the plan.** Follow `references/execplan.md` to the letter: research
   the repository, then fill in every section of its skeleton. Change no product
   code while planning.
   - **Timebox it.** Use the limit the user or a brief names, or about 30
     minutes for a follow-up or a ticket that touches a few files: on a small
     change, a long plan delays the fix more than it lowers the risk. When time
     runs out, write what is still unknown into the plan as a risk or a
     prototyping milestone, and go on to the review.
   - **Stay in this repository.** Plan from its code and the documentation of
     what it depends on, not from an upstream project's source code: reading
     that source costs planning time and still doesn't show how it behaves here.
     If the plan depends on how a library behaves inside, make checking that a
     prototyping milestone (`references/execplan.md`, "Researching a Design"),
     so the implementer settles it with running code.
2. **Save it outside the repository.** Use the location rules in
   `references/execplan.md`, "Where the plan lives": a place the user names, then
   one the repository's `AGENTS.md` or `CLAUDE.md` names, then the session's own
   folder. Never write the plan into the repository unless the user asks for it.
3. **Review it.** Run a rubber-duck review and a security review of the plan, as
   `references/review-briefs.md` describes. Check each finding against the
   repository, revise the plan for the ones that hold, and record every decision
   in its `Decision Log`.
   - **Small work gets one pass.** For a follow-up or a ticket that touches a
     few files, run one rubber-duck pass, and add the security review only when
     the plan touches authentication, permissions, money, secrets, or input
     from outside. Revise once and ask for approval, without another round:
     each round costs more than it finds on a small change.
   - **Keep the scope.** A finding outside the plan's scope doesn't widen it.
     Record it in the `Decision Log` as a proposed follow-up, so the user
     decides whether to file it.
4. **Ask for approval.** Report the plan's full absolute path, a short summary,
   what the reviews changed, the proposed follow-ups, and the decisions that
   need the user. Then wait for approval before anything is implemented.

Approval ends this skill's job. Implementation runs from the `cng-implement`
skill, and only when the user asks for it.
