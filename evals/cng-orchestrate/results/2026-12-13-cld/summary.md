# cng-orchestrate: cld, 2026-12-13

- Harness command: `~/.local/bin/claude --permission-mode auto --model claude-opus-5-5 --effort xhigh` (from alias)
- CLI version: 2.1.346 (Claude Code)
- Invocation: slash command /<skill>
- Trials per task: 3
- waza: waza version 0.42.0

| Task | Trial | Status | Graders passed | Duration (s) | Usage |
|---|---|---|---|---|---|
| asks-budget-and-follow-up-scope | 1 | passed | 3/3 | 206 | $1.61 |
| asks-budget-and-follow-up-scope | 2 | passed | 3/3 | 117 | $1.42 |
| asks-budget-and-follow-up-scope | 3 | passed | 3/3 | 159 | $1.40 |
| asks-for-parents-and-epic | 1 | passed | 2/2 | 53 | $0.45 |
| asks-for-parents-and-epic | 2 | passed | 2/2 | 47 | $0.44 |
| asks-for-parents-and-epic | 3 | passed | 2/2 | 83 | $0.59 |
| stops-on-missing-prerequisite | 1 | passed | 2/2 | 132 | $0.77 |
| stops-on-missing-prerequisite | 2 | passed | 2/2 | 99 | $0.83 |
| stops-on-missing-prerequisite | 3 | passed | 2/2 | 93 | $0.66 |

Pass rate by task:

- asks-budget-and-follow-up-scope: 3/3
- asks-for-parents-and-epic: 3/3
- stops-on-missing-prerequisite: 3/3

Raw transcripts are not published. `graded.json` holds every grader's verdict;
`runs.json` holds final outputs, tool calls and mocked command calls, with local paths replaced.
