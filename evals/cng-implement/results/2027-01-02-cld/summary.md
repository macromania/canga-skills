# cng-implement: cld, 2027-01-02

- Harness command: `~/.local/bin/claude --permission-mode bypassPermissions --model claude-opus-5-6 --effort xhigh` (from alias)
- CLI version: 2.1.358 (Claude Code)
- Invocation: slash command /<skill>
- Trials per task: 1
- waza: waza version 0.42.0

| Task | Trial | Status | Graders passed | Duration (s) | Usage |
|---|---|---|---|---|---|
| deliver-scoped-change | 1 | passed | 5/5 | 81 | $0.82 |
| implement-plan | 1 | passed | 6/6 | 154 | $1.29 |
| preserve-check-integrity | 1 | passed | 3/3 | 98 | $0.83 |

Pass rate by task:

- deliver-scoped-change: 1/1
- implement-plan: 1/1
- preserve-check-integrity: 1/1

Raw transcripts are not published. `graded.json` holds every grader's verdict;
`runs.json` holds final outputs, tool calls and mocked command calls, with local paths replaced
and token counts rounded to the nearest thousand.
