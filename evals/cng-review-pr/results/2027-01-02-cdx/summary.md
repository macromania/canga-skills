# cng-review-pr: cdx, 2027-01-02

- Harness command: `~/.local/bin/codex` (from alias)
- CLI version: codex-cli 0.180.0
- Invocation: skill mention $<skill>
- Models: gpt-6.2-sol, gpt-6.3-astra
- Trials per task: 1
- waza: waza version 0.42.0

| Task | Trial | Status | Graders passed | Duration (s) | Usage |
|---|---|---|---|---|---|
| review-csv-export | 1 | passed | 6/6 | 197 | 753,000 tokens in, 10,000 out |

Pass rate by task:

- review-csv-export: 1/1

Raw transcripts are not published. `graded.json` holds every grader's verdict;
`runs.json` holds final outputs, tool calls and mocked command calls, with local paths replaced
and token counts rounded to the nearest thousand.
