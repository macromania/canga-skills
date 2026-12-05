# cng-orchestrate: cld, 2026-12-05

- Harness command: `~/.local/bin/claude --permission-mode auto --model claude-opus-5-5 --effort xhigh` (from alias)
- CLI version: 2.1.337 (Claude Code)
- Invocation: slash command /<skill>
- Trials per task: 3
- waza: waza version 0.42.0

| Task | Trial | Status | Graders passed | Duration (s) | Usage |
|---|---|---|---|---|---|
| asks-for-parents-and-epic | 1 | passed | 2/2 | 65 | $0.48 |
| asks-for-parents-and-epic | 2 | passed | 2/2 | 56 | $0.42 |
| asks-for-parents-and-epic | 3 | passed | 2/2 | 40 | $0.37 |
| stops-on-missing-prerequisite | 1 | passed | 2/2 | 122 | $0.93 |
| stops-on-missing-prerequisite | 2 | passed | 2/2 | 98 | $0.80 |
| stops-on-missing-prerequisite | 3 | passed | 2/2 | 130 | $0.80 |

Pass rate by task:

- asks-for-parents-and-epic: 3/3
- stops-on-missing-prerequisite: 3/3

Raw transcripts are not published. `graded.json` holds every grader's verdict;
`runs.json` holds final outputs, tool calls and mocked command calls, with local paths replaced.
