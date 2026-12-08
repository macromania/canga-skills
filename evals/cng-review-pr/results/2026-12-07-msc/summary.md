# cng-review-pr: msc, 2026-12-07

- Harness command: `~/.local/bin/copilot --allow-all --model claude-opus-5.5 --reasoning-effort xhigh` (from default)
- CLI version: GitHub Copilot CLI 1.0.122-1.
- Invocation: skill tool, disable-model-invocation removed in the eval copy
- Trials per task: 3
- waza: waza version 0.42.0

| Task | Trial | Status | Graders passed | Duration (s) | Usage |
|---|---|---|---|---|---|
| review-csv-export | 1 | passed | 6/6 | 383 | 15 premium requests |
| review-csv-export | 2 | passed | 6/6 | 376 | 15 premium requests |
| review-csv-export | 3 | passed | 6/6 | 382 | 15 premium requests |

Pass rate by task:

- review-csv-export: 3/3

Raw transcripts are not published. `graded.json` holds every grader's verdict;
`runs.json` holds final outputs, tool calls and mocked command calls, with local paths replaced.
