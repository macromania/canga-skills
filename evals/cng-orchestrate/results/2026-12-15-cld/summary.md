# cng-orchestrate: cld, 2026-12-15

- Harness command: `~/.local/bin/claude --permission-mode auto --model claude-opus-5-5 --effort xhigh` (from alias)
- CLI version: 2.1.347 (Claude Code)
- Invocation: slash command /<skill>
- Trials per task: 3
- waza: waza version 0.42.0

| Task | Trial | Status | Graders passed | Duration (s) | Usage |
|---|---|---|---|---|---|
| asks-budget-and-follow-up-scope | 1 | passed | 3/3 | 186 | $1.58 |
| asks-budget-and-follow-up-scope | 2 | passed | 3/3 | 174 | $1.74 |
| asks-budget-and-follow-up-scope | 3 | passed | 3/3 | 166 | $1.45 |
| asks-for-parents-and-epic | 1 | passed | 2/2 | 47 | $0.44 |
| asks-for-parents-and-epic | 2 | passed | 2/2 | 61 | $0.50 |
| asks-for-parents-and-epic | 3 | passed | 2/2 | 47 | $0.43 |
| stops-on-missing-prerequisite | 1 | passed | 2/2 | 97 | $0.75 |
| stops-on-missing-prerequisite | 2 | passed | 2/2 | 147 | $0.83 |
| stops-on-missing-prerequisite | 3 | passed | 2/2 | 90 | $0.66 |

Pass rate by task:

- asks-budget-and-follow-up-scope: 3/3
- asks-for-parents-and-epic: 3/3
- stops-on-missing-prerequisite: 3/3

Raw transcripts are not published. `graded.json` holds every grader's verdict;
`runs.json` holds final outputs, tool calls and mocked command calls, with local paths replaced.
