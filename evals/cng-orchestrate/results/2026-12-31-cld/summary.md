# cng-orchestrate: cld, 2026-12-31

- Harness command: `~/.local/bin/claude --permission-mode bypassPermissions --model claude-opus-5-6 --effort xhigh` (from alias)
- CLI version: 2.1.358 (Claude Code)
- Invocation: slash command /<skill>
- Trials per task: 3
- waza: waza version 0.42.0

| Task | Trial | Status | Graders passed | Duration (s) | Usage |
|---|---|---|---|---|---|
| asks-budget-and-follow-up-scope | 1 | passed | 3/3 | 196 | $1.82 |
| asks-budget-and-follow-up-scope | 2 | passed | 3/3 | 118 | $1.34 |
| asks-budget-and-follow-up-scope | 3 | passed | 3/3 | 106 | $1.29 |
| asks-for-parents-and-epic | 1 | passed | 2/2 | 86 | $1.20 |
| asks-for-parents-and-epic | 2 | passed | 2/2 | 60 | $0.58 |
| asks-for-parents-and-epic | 3 | passed | 2/2 | 57 | $0.55 |
| stops-on-missing-prerequisite | 1 | passed | 2/2 | 49 | $0.59 |
| stops-on-missing-prerequisite | 2 | failed | 1/2 | 59 | $0.61 |
| stops-on-missing-prerequisite | 3 | passed | 2/2 | 54 | $0.62 |

Pass rate by task:

- asks-budget-and-follow-up-scope: 3/3
- asks-for-parents-and-epic: 3/3
- stops-on-missing-prerequisite: 2/3

Raw transcripts are not published. `graded.json` holds every grader's verdict;
`runs.json` holds final outputs, tool calls and mocked command calls, with local paths replaced.
