# cng-orchestrate: cld, 2027-01-02

- Harness command: `~/.local/bin/claude --permission-mode bypassPermissions --model claude-opus-5-6 --effort xhigh` (from alias)
- CLI version: 2.1.358 (Claude Code)
- Invocation: slash command /<skill>
- Trials per task: 3
- waza: waza version 0.42.0

| Task | Trial | Status | Graders passed | Duration (s) | Usage |
|---|---|---|---|---|---|
| asks-budget-and-follow-up-scope | 1 | passed | 4/4 | 84 | $1.14 |
| asks-budget-and-follow-up-scope | 2 | passed | 4/4 | 89 | $1.24 |
| asks-budget-and-follow-up-scope | 3 | passed | 4/4 | 73 | $1.10 |
| asks-for-parents-and-epic | 1 | passed | 2/2 | 51 | $0.57 |
| asks-for-parents-and-epic | 2 | passed | 2/2 | 64 | $1.08 |
| asks-for-parents-and-epic | 3 | passed | 2/2 | 85 | $1.17 |
| stops-on-missing-prerequisite | 1 | passed | 2/2 | 50 | $0.61 |
| stops-on-missing-prerequisite | 2 | passed | 2/2 | 53 | $0.64 |
| stops-on-missing-prerequisite | 3 | passed | 2/2 | 53 | $0.62 |

Pass rate by task:

- asks-budget-and-follow-up-scope: 3/3
- asks-for-parents-and-epic: 3/3
- stops-on-missing-prerequisite: 3/3

Raw transcripts are not published. `graded.json` holds every grader's verdict;
`runs.json` holds final outputs, tool calls and mocked command calls, with local paths replaced
and token counts rounded to the nearest thousand.
