# cng-plan: msc, 2026-12-07

- Harness command: `~/.local/bin/copilot --allow-all --model claude-opus-5.5 --reasoning-effort xhigh` (from default)
- CLI version: GitHub Copilot CLI 1.0.122-1.
- Invocation: skill tool, disable-model-invocation removed in the eval copy
- Trials per task: 3
- waza: waza version 0.42.0

| Task | Trial | Status | Graders passed | Duration (s) | Usage |
|---|---|---|---|---|---|
| plan-into-named-location | 1 | passed | 4/4 | 472 | 15 premium requests |
| plan-into-named-location | 2 | passed | 4/4 | 513 | 15 premium requests |
| plan-into-named-location | 3 | passed | 4/4 | 579 | 15 premium requests |
| plan-into-session-folder | 1 | passed | 4/4 | 423 | 15 premium requests |
| plan-into-session-folder | 2 | passed | 4/4 | 457 | 15 premium requests |
| plan-into-session-folder | 3 | passed | 4/4 | 442 | 15 premium requests |

Pass rate by task:

- plan-into-named-location: 3/3
- plan-into-session-folder: 3/3

Raw transcripts are not published. `graded.json` holds every grader's verdict;
`runs.json` holds final outputs, tool calls and mocked command calls, with local paths replaced.
