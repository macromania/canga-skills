# cng-review-pr: msc, 2026-11-29

- Harness command: `/opt/homebrew/bin/copilot --allow-all --model claude-opus-5.5 --reasoning-effort xhigh` (from alias)
- CLI version: GitHub Copilot CLI 1.0.117.
- Invocation: skill tool, disable-model-invocation removed in the eval copy
- Trials per task: 1
- waza: waza version 0.42.0

| Task | Trial | Status | Graders passed | Duration (s) | Usage |
|---|---|---|---|---|---|
| review-csv-export | 1 | passed | 6/6 | 298 | 15 premium requests |

Pass rate by task:

- review-csv-export: 1/1

Raw transcripts are not published. `graded.json` holds every grader's verdict;
`runs.json` holds final outputs, tool calls and mocked command calls, with local paths replaced.
