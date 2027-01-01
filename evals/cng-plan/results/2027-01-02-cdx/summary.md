# cng-plan: cdx, 2027-01-02

- Harness command: `~/.local/bin/codex` (from alias)
- CLI version: codex-cli 0.180.0
- Invocation: skill mention $<skill>
- Models: gpt-6.2-sol, gpt-6.3-astra
- Trials per task: 1
- waza: waza version 0.42.0

| Task | Trial | Status | Graders passed | Duration (s) | Usage |
|---|---|---|---|---|---|
| plan-into-named-location | 1 | passed | 4/4 | 145 | 562,000 tokens in, 7,000 out |
| plan-into-session-folder | 1 | passed | 4/4 | 182 | 734,000 tokens in, 8,000 out |

Pass rate by task:

- plan-into-named-location: 1/1
- plan-into-session-folder: 1/1

Raw transcripts are not published. `graded.json` holds every grader's verdict;
`runs.json` holds final outputs, tool calls and mocked command calls, with local paths replaced
and token counts rounded to the nearest thousand.
