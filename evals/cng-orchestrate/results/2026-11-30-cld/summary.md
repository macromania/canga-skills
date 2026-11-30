# cng-orchestrate: cld, 2026-11-30

- Harness command: `~/.local/bin/claude --permission-mode auto --model claude-opus-5-5 --effort xhigh` (from alias)
- CLI version: 2.1.332 (Claude Code)
- Invocation: slash command /<skill>
- Trials per task: 3
- waza: waza version 0.42.0

| Task | Trial | Status | Graders passed | Duration (s) | Usage |
|---|---|---|---|---|---|
| asks-for-parents-and-epic | 1 | passed | 2/2 | 79 | $0.48 |
| asks-for-parents-and-epic | 2 | passed | 2/2 | 54 | $0.39 |
| asks-for-parents-and-epic | 3 | passed | 2/2 | 84 | $0.48 |
| stops-on-missing-prerequisite | 1 | passed | 2/2 | 79 | $0.45 |
| stops-on-missing-prerequisite | 2 | passed | 2/2 | 159 | $0.88 |
| stops-on-missing-prerequisite | 3 | passed | 2/2 | 157 | $0.82 |

Pass rate by task:

- asks-for-parents-and-epic: 3/3
- stops-on-missing-prerequisite: 3/3

Raw transcripts are not published. `graded.json` holds every grader's verdict;
`runs.json` holds final outputs, tool calls and mocked command calls, with local paths replaced.
