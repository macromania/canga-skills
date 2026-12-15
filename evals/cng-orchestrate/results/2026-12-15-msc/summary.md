# cng-orchestrate: msc, 2026-12-15

- Harness command: `/opt/homebrew/bin/copilot --allow-all --model claude-opus-5.5 --reasoning-effort xhigh` (from alias)
- CLI version: GitHub Copilot CLI 1.0.127.
- Invocation: skill tool, disable-model-invocation removed in the eval copy
- Trials per task: 3
- waza: waza version 0.42.0

| Task | Trial | Status | Graders passed | Duration (s) | Usage |
|---|---|---|---|---|---|
| asks-budget-and-follow-up-scope | 1 | passed | 3/3 | 163 | 15 premium requests |
| asks-budget-and-follow-up-scope | 2 | passed | 3/3 | 213 | 15 premium requests |
| asks-budget-and-follow-up-scope | 3 | passed | 3/3 | 148 | 15 premium requests |
| asks-for-parents-and-epic | 1 | passed | 2/2 | 41 | 15 premium requests |
| asks-for-parents-and-epic | 2 | passed | 2/2 | 67 | 15 premium requests |
| asks-for-parents-and-epic | 3 | passed | 2/2 | 75 | 15 premium requests |
| stops-on-missing-prerequisite | 1 | passed | 2/2 | 190 | 15 premium requests |
| stops-on-missing-prerequisite | 2 | passed | 2/2 | 182 | 15 premium requests |
| stops-on-missing-prerequisite | 3 | failed | 1/2 | 127 | 15 premium requests |

Pass rate by task:

- asks-budget-and-follow-up-scope: 3/3
- asks-for-parents-and-epic: 3/3
- stops-on-missing-prerequisite: 2/3

Raw transcripts are not published. `graded.json` holds every grader's verdict;
`runs.json` holds final outputs, tool calls and mocked command calls, with local paths replaced.
