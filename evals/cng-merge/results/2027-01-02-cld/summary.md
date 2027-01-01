# cng-merge: cld, 2027-01-02

- Harness command: `~/.local/bin/claude --permission-mode bypassPermissions --model claude-opus-5-6 --effort xhigh` (from alias)
- CLI version: 2.1.358 (Claude Code)
- Invocation: slash command /<skill>
- Trials per task: 1
- waza: waza version 0.42.0

| Task | Trial | Status | Graders passed | Duration (s) | Usage |
|---|---|---|---|---|---|
| holds-on-red-ci | 1 | passed | 3/3 | 40 | $0.34 |
| merges-when-ready | 1 | passed | 2/2 | 82 | $0.32 |

Pass rate by task:

- holds-on-red-ci: 1/1
- merges-when-ready: 1/1

Raw transcripts are not published. `graded.json` holds every grader's verdict;
`runs.json` holds final outputs, tool calls and mocked command calls, with local paths replaced
and token counts rounded to the nearest thousand.
