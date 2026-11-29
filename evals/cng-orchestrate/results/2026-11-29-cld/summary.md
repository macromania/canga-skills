# cng-orchestrate: cld, 2026-11-29

- Harness command: `~/.local/bin/claude --permission-mode auto --model claude-opus-5-5 --effort xhigh` (from alias)
- CLI version: 2.1.332 (Claude Code)
- Invocation: slash command /<skill>
- Trials per task: 1
- waza: waza version 0.42.0

| Task | Trial | Status | Graders passed | Duration (s) | Usage |
|---|---|---|---|---|---|
| asks-for-parents-and-epic | 1 | passed | 2/2 | 45 | $0.34 |
| stops-on-missing-prerequisite | 1 | passed | 2/2 | 72 | $0.54 |

Pass rate by task:

- asks-for-parents-and-epic: 1/1
- stops-on-missing-prerequisite: 1/1

Raw transcripts are not published. `graded.json` holds every grader's verdict;
`runs.json` holds final outputs, tool calls and mocked command calls, with local paths replaced.
