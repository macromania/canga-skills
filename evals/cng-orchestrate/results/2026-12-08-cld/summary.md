# cng-orchestrate: cld, 2026-12-08

- Harness command: `~/.local/bin/claude --permission-mode auto --model claude-opus-5-5 --effort xhigh` (from alias)
- CLI version: 2.1.339 (Claude Code)
- Invocation: slash command /<skill>
- Trials per task: 3
- waza: waza version 0.42.0

| Task | Trial | Status | Graders passed | Duration (s) | Usage |
|---|---|---|---|---|---|
| asks-for-parents-and-epic | 1 | passed | 2/2 | 71 | $0.46 |
| asks-for-parents-and-epic | 2 | passed | 2/2 | 54 | $0.46 |
| asks-for-parents-and-epic | 3 | passed | 2/2 | 47 | $0.44 |
| stops-on-missing-prerequisite | 1 | passed | 2/2 | 69 | $0.51 |
| stops-on-missing-prerequisite | 2 | passed | 2/2 | 120 | $0.80 |
| stops-on-missing-prerequisite | 3 | passed | 2/2 | 107 | $0.69 |

Pass rate by task:

- asks-for-parents-and-epic: 3/3
- stops-on-missing-prerequisite: 3/3

Raw transcripts are not published. `graded.json` holds every grader's verdict;
`runs.json` holds final outputs, tool calls and mocked command calls, with local paths replaced.
