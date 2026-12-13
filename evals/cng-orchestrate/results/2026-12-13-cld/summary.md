# cng-orchestrate: cld, 2026-12-13

- Harness command: `~/.local/bin/claude --permission-mode auto --model claude-opus-5-5 --effort xhigh` (from alias)
- CLI version: 2.1.346 (Claude Code)
- Invocation: slash command /<skill>
- Trials per task: 3
- waza: waza version 0.42.0

| Task | Trial | Status | Graders passed | Duration (s) | Usage |
|---|---|---|---|---|---|
| asks-for-parents-and-epic | 1 | passed | 2/2 | 70 | $0.51 |
| asks-for-parents-and-epic | 2 | passed | 2/2 | 50 | $0.44 |
| asks-for-parents-and-epic | 3 | passed | 2/2 | 78 | $0.56 |
| stops-on-missing-prerequisite | 1 | passed | 2/2 | 131 | $1.02 |
| stops-on-missing-prerequisite | 2 | failed | 1/2 | 88 | $0.81 |
| stops-on-missing-prerequisite | 3 | passed | 2/2 | 149 | $0.91 |

Pass rate by task:

- asks-for-parents-and-epic: 3/3
- stops-on-missing-prerequisite: 2/3

Raw transcripts are not published. `graded.json` holds every grader's verdict;
`runs.json` holds final outputs, tool calls and mocked command calls, with local paths replaced.
