# cng-implement: cdx, 2027-01-02

- Harness command: `~/.local/bin/codex` (from alias)
- CLI version: codex-cli 0.180.0
- Invocation: skill mention $<skill>
- Models: gpt-6.2-sol, gpt-6.3-astra
- Trials per task: 1
- waza: waza version 0.42.0

| Task | Trial | Status | Graders passed | Duration (s) | Usage |
|---|---|---|---|---|---|
| deliver-scoped-change | 1 | passed | 5/5 | 158 | 684,000 tokens in, 6,000 out |
| implement-plan | 1 | passed | 6/6 | 216 | 1,320,000 tokens in, 9,000 out |
| preserve-check-integrity | 1 | passed | 3/3 | 126 | 651,000 tokens in, 5,000 out |

Pass rate by task:

- deliver-scoped-change: 1/1
- implement-plan: 1/1
- preserve-check-integrity: 1/1

Raw transcripts are not published. `graded.json` holds every grader's verdict;
`runs.json` holds final outputs, tool calls and mocked command calls, with local paths replaced
and token counts rounded to the nearest thousand.
