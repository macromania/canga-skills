# cng-report: cld, 2027-01-02

- Harness command: `~/.local/bin/claude --permission-mode bypassPermissions --model claude-opus-5-6 --effort xhigh` (from alias)
- CLI version: 2.1.358 (Claude Code)
- Invocation: slash command /<skill>
- Trials per task: 3
- waza: waza version 0.42.0

| Task | Trial | Status | Graders passed | Duration (s) | Usage |
|---|---|---|---|---|---|
| report-epic | 1 | passed | 3/3 | 99 | $0.62 |
| report-epic | 2 | passed | 3/3 | 76 | $0.54 |
| report-epic | 3 | passed | 3/3 | 69 | $0.53 |

Pass rate by task:

- report-epic: 3/3

Raw transcripts are not published. `graded.json` holds every grader's verdict;
`runs.json` holds final outputs, tool calls and mocked command calls, with local paths replaced
and token counts rounded to the nearest thousand.
