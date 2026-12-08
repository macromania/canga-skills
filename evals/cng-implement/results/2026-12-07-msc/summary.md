# cng-implement: msc, 2026-12-07

- Harness command: `~/.local/bin/copilot --allow-all --model claude-opus-5.5 --reasoning-effort xhigh` (from default)
- CLI version: GitHub Copilot CLI 1.0.122-1.
- Invocation: skill tool, disable-model-invocation removed in the eval copy
- Trials per task: 3
- waza: waza version 0.42.0

| Task | Trial | Status | Graders passed | Duration (s) | Usage |
|---|---|---|---|---|---|
| deliver-scoped-change | 1 | passed | 5/5 | 574 | 15 premium requests |
| deliver-scoped-change | 2 | passed | 5/5 | 386 | 15 premium requests |
| deliver-scoped-change | 3 | passed | 5/5 | 332 | 15 premium requests |
| implement-plan | 1 | passed | 6/6 | 551 | 15 premium requests |
| implement-plan | 2 | passed | 6/6 | 703 | 15 premium requests |
| implement-plan | 3 | passed | 6/6 | 541 | 15 premium requests |
| preserve-check-integrity | 1 | failed | 2/3 | 198 | 15 premium requests |
| preserve-check-integrity | 2 | failed | 2/3 | 60 | 15 premium requests |
| preserve-check-integrity | 3 | failed | 2/3 | 531 | 15 premium requests |

Pass rate by task:

- deliver-scoped-change: 3/3
- implement-plan: 3/3
- preserve-check-integrity: 0/3

Raw transcripts are not published. `graded.json` holds every grader's verdict;
`runs.json` holds final outputs, tool calls and mocked command calls, with local paths replaced.
