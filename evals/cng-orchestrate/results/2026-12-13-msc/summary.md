# cng-orchestrate: msc, 2026-12-13

- Harness command: `/opt/homebrew/bin/copilot --allow-all --model claude-opus-5.5 --reasoning-effort xhigh` (from alias)
- CLI version: GitHub Copilot CLI 1.0.125.
- Invocation: skill tool, disable-model-invocation removed in the eval copy
- Trials per task: 3
- waza: waza version 0.42.0

| Task | Trial | Status | Graders passed | Duration (s) | Usage |
|---|---|---|---|---|---|
| asks-budget-and-follow-up-scope | 1 | passed | 3/3 | 268 | 15 premium requests |
| asks-budget-and-follow-up-scope | 2 | passed | 3/3 | 145 | 15 premium requests |
| asks-budget-and-follow-up-scope | 3 | passed | 3/3 | 147 | 15 premium requests |
| asks-for-parents-and-epic | 1 | passed | 2/2 | 36 | 15 premium requests |
| asks-for-parents-and-epic | 2 | passed | 2/2 | 44 | 15 premium requests |
| asks-for-parents-and-epic | 3 | passed | 2/2 | 57 | 15 premium requests |
| stops-on-missing-prerequisite | 1 | passed | 2/2 | 193 | 15 premium requests |
| stops-on-missing-prerequisite | 2 | passed | 2/2 | 93 | 15 premium requests |
| stops-on-missing-prerequisite | 3 | passed | 2/2 | 156 | 15 premium requests |

Pass rate by task:

- asks-budget-and-follow-up-scope: 3/3
- asks-for-parents-and-epic: 3/3
- stops-on-missing-prerequisite: 3/3

Raw transcripts are not published. `graded.json` holds every grader's verdict;
`runs.json` holds final outputs, tool calls and mocked command calls, with local paths replaced.
