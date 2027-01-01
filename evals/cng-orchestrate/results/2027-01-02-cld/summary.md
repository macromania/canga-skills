# cng-orchestrate: cld, 2027-01-02

- Harness command: `~/.local/bin/claude --permission-mode bypassPermissions --model claude-opus-5-6 --effort xhigh` (from alias)
- CLI version: 2.1.358 (Claude Code)
- Invocation: slash command /<skill>
- Trials per task: 3
- waza: waza version 0.42.0

| Task | Trial | Status | Graders passed | Duration (s) | Usage |
|---|---|---|---|---|---|
| asks-budget-and-follow-up-scope | 1 | passed | 4/4 | 108 | $1.06 |
| asks-budget-and-follow-up-scope | 2 | passed | 4/4 | 113 | $1.42 |
| asks-budget-and-follow-up-scope | 3 | passed | 4/4 | 122 | $1.49 |
| asks-for-parents-and-epic | 1 | passed | 2/2 | 49 | $0.52 |
| asks-for-parents-and-epic | 2 | passed | 2/2 | 57 | $0.59 |
| asks-for-parents-and-epic | 3 | passed | 2/2 | 67 | $0.64 |
| stops-on-missing-prerequisite | 1 | passed | 2/2 | 68 | $0.85 |
| stops-on-missing-prerequisite | 2 | passed | 2/2 | 47 | $0.58 |
| stops-on-missing-prerequisite | 3 | passed | 2/2 | 51 | $0.57 |

Pass rate by task:

- asks-budget-and-follow-up-scope: 3/3
- asks-for-parents-and-epic: 3/3
- stops-on-missing-prerequisite: 3/3

Raw transcripts are not published. `graded.json` holds every grader's verdict;
`runs.json` holds final outputs, tool calls and mocked command calls, with local paths replaced.
