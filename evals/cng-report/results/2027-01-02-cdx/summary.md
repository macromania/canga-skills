# cng-report: cdx, 2027-01-02

- Harness command: `~/.local/bin/codex` (from alias)
- CLI version: codex-cli 0.180.0
- Invocation: skill mention $<skill>
- Models: gpt-6.3-astra
- Trials per task: 1
- waza: waza version 0.42.0

| Task | Trial | Status | Graders passed | Duration (s) | Usage |
|---|---|---|---|---|---|
| report-epic | 1 | passed | 3/3 | 213 | 438,000 tokens in, 8,000 out |

Pass rate by task:

- report-epic: 1/1

Raw transcripts are not published. `graded.json` holds every grader's verdict;
`runs.json` holds final outputs, tool calls and mocked command calls, with local paths replaced
and token counts rounded to the nearest thousand.
