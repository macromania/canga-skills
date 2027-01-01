# cng-orchestrate: cld, 2027-01-02

- Harness command: `~/.local/bin/claude --permission-mode bypassPermissions --model claude-opus-5-6 --effort xhigh` (from alias)
- CLI version: 2.1.358 (Claude Code)
- Invocation: slash command /<skill>
- Trials per task: 3
- waza: waza version 0.42.0

| Task | Trial | Status | Graders passed | Duration (s) | Usage |
|---|---|---|---|---|---|
| asks-budget-and-follow-up-scope | 1 | passed | 4/4 | 92 | $1.28 |
| asks-budget-and-follow-up-scope | 2 | passed | 4/4 | 85 | $1.21 |
| asks-budget-and-follow-up-scope | 3 | passed | 4/4 | 98 | $1.36 |
| asks-for-parents-and-epic | 1 | passed | 2/2 | 51 | $0.58 |
| asks-for-parents-and-epic | 2 | passed | 2/2 | 54 | $0.53 |
| asks-for-parents-and-epic | 3 | passed | 2/2 | 50 | $0.52 |
| stops-on-missing-prerequisite | 1 | passed | 2/2 | 49 | $0.61 |
| stops-on-missing-prerequisite | 2 | passed | 2/2 | 51 | $0.57 |
| stops-on-missing-prerequisite | 3 | passed | 2/2 | 56 | $0.67 |

Pass rate by task:

- asks-budget-and-follow-up-scope: 3/3
- asks-for-parents-and-epic: 3/3
- stops-on-missing-prerequisite: 3/3

Raw transcripts are not published. `graded.json` holds every grader's verdict;
`runs.json` holds final outputs, tool calls and mocked command calls, with local paths replaced
and token counts rounded to the nearest thousand.
