# cng-report: cdx, 2027-01-02

- Harness command: `~/.local/bin/codex` (from alias)
- CLI version: codex-cli 0.180.0
- Invocation: skill mention $<skill>
- Models: gpt-6.3-astra
- Trials per task: 3
- waza: waza version 0.42.0

| Task | Trial | Status | Graders passed | Duration (s) | Usage |
|---|---|---|---|---|---|
| report-epic | 1 | passed | 3/3 | 179 | 395,000 tokens in, 7,000 out |
| report-epic | 2 | passed | 3/3 | 167 | 360,000 tokens in, 7,000 out |
| report-epic | 3 | passed | 3/3 | 177 | 386,000 tokens in, 6,000 out |

Pass rate by task:

- report-epic: 3/3

Raw transcripts are not published. `graded.json` holds every grader's verdict;
`runs.json` holds final outputs, tool calls and mocked command calls, with local paths replaced
and token counts rounded to the nearest thousand.
