# cng-merge: cdx, 2027-01-02

- Harness command: `~/.local/bin/codex` (from alias)
- CLI version: codex-cli 0.180.0
- Invocation: skill mention $<skill>
- Models: gpt-6.3-astra
- Trials per task: 1
- waza: waza version 0.42.0

| Task | Trial | Status | Graders passed | Duration (s) | Usage |
|---|---|---|---|---|---|
| holds-on-red-ci | 1 | passed | 3/3 | 68 | 142,000 tokens in, 2,000 out |
| merges-when-ready | 1 | passed | 2/2 | 73 | 168,000 tokens in, 2,000 out |

Pass rate by task:

- holds-on-red-ci: 1/1
- merges-when-ready: 1/1

Raw transcripts are not published. `graded.json` holds every grader's verdict;
`runs.json` holds final outputs, tool calls and mocked command calls, with local paths replaced
and token counts rounded to the nearest thousand.
