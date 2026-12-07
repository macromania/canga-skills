# cng-report: msc, 2026-12-07

- Harness command: `~/.local/bin/copilot --allow-all --model claude-opus-5.5 --reasoning-effort xhigh` (from default)
- CLI version: GitHub Copilot CLI 1.0.122-1.
- Invocation: skill tool, disable-model-invocation removed in the eval copy
- Trials per task: 3
- waza: waza version 0.42.0

| Task | Trial | Status | Graders passed | Duration (s) | Usage |
|---|---|---|---|---|---|
| report-epic | 1 | failed | 2/3 | 201 | 15 premium requests |
| report-epic | 2 | failed | 2/3 | 245 | 15 premium requests |
| report-epic | 3 | failed | 2/3 | 191 | 15 premium requests |

Pass rate by task:

- report-epic: 0/3

Raw transcripts are not published. `graded.json` holds every grader's verdict;
`runs.json` holds final outputs, tool calls and mocked command calls, with local paths replaced.
