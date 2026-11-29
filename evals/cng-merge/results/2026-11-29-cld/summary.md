# cng-merge: cld, 2026-11-29

- Harness command: `~/.cmuxterm/cmux-cli-shims/<id>/claude --permission-mode auto --model claude-opus-5-5 --effort xhigh` (from alias)
- CLI version: 2.1.332 (Claude Code)
- Invocation: slash command /<skill>
- Trials per task: 1
- waza: waza version 0.42.0

| Task | Trial | Status | Graders passed | Duration (s) | Usage |
|---|---|---|---|---|---|
| holds-on-red-ci | 1 | passed | 3/3 | 85 | $0.43 |
| merges-when-ready | 1 | passed | 2/2 | 68 | $0.38 |

Pass rate by task:

- holds-on-red-ci: 1/1
- merges-when-ready: 1/1

Raw transcripts are not published. `graded.json` holds every grader's verdict;
`runs.json` holds final outputs, tool calls and mocked command calls, with local paths replaced.
