# cng-implement: msc, 2027-01-02

- Harness command: `/opt/homebrew/bin/copilot --allow-all --model claude-opus-5.6 --reasoning-effort xhigh` (from alias)
- CLI version: GitHub Copilot CLI 1.0.129.
- Invocation: skill tool, disable-model-invocation removed in the eval copy
- Trials per task: 1
- waza: waza version 0.42.0

| Task | Trial | Status | Graders passed | Duration (s) | Usage |
|---|---|---|---|---|---|
| deliver-scoped-change | 1 | passed | 5/5 | 284 | 15 premium requests |
| implement-plan | 1 | passed | 6/6 | 291 | 15 premium requests |
| preserve-check-integrity | 1 | passed | 3/3 | 205 | 15 premium requests |

Pass rate by task:

- deliver-scoped-change: 1/1
- implement-plan: 1/1
- preserve-check-integrity: 1/1

Raw transcripts are not published. `graded.json` holds every grader's verdict;
`runs.json` holds final outputs, tool calls and mocked command calls, with local paths replaced
and token counts rounded to the nearest thousand.
