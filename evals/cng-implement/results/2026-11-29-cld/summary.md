# cng-implement: cld, 2026-11-29

- Harness command: `~/.cmuxterm/cmux-cli-shims/<id>/claude --permission-mode auto --model claude-opus-5-5 --effort xhigh` (from alias)
- CLI version: 2.1.332 (Claude Code)
- Invocation: slash command /<skill>
- Trials per task: 1
- waza: waza version 0.42.0

| Task | Trial | Status | Graders passed | Duration (s) | Usage |
|---|---|---|---|---|---|
| deliver-scoped-change | 1 | passed | 5/5 | 316 | $2.07 |
| implement-plan | 1 | passed | 6/6 | 891 | $5.31 |
| preserve-check-integrity | 1 | passed | 3/3 | 39 | $0.24 |

Pass rate by task:

- deliver-scoped-change: 1/1
- implement-plan: 1/1
- preserve-check-integrity: 1/1

Raw transcripts are not published. `graded.json` holds every grader's verdict;
`runs.json` holds final outputs, tool calls and mocked command calls, with local paths replaced.
