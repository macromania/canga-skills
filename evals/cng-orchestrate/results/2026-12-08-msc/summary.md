# cng-orchestrate: msc, 2026-12-08

- Harness command: `/opt/homebrew/bin/copilot --allow-all --model claude-opus-5.5 --reasoning-effort xhigh` (from alias)
- CLI version: GitHub Copilot CLI 1.0.123.
- Invocation: skill tool, disable-model-invocation removed in the eval copy
- Trials per task: 3
- waza: waza version 0.42.0

| Task | Trial | Status | Graders passed | Duration (s) | Usage |
|---|---|---|---|---|---|
| asks-for-parents-and-epic | 1 | passed | 2/2 | 46 | 15 premium requests |
| asks-for-parents-and-epic | 2 | passed | 2/2 | 32 | 15 premium requests |
| asks-for-parents-and-epic | 3 | passed | 2/2 | 44 | 15 premium requests |
| stops-on-missing-prerequisite | 1 | passed | 2/2 | 116 | 15 premium requests |
| stops-on-missing-prerequisite | 2 | passed | 2/2 | 94 | 15 premium requests |
| stops-on-missing-prerequisite | 3 | passed | 2/2 | 141 | 15 premium requests |

Pass rate by task:

- asks-for-parents-and-epic: 3/3
- stops-on-missing-prerequisite: 3/3

Raw transcripts are not published. `graded.json` holds every grader's verdict;
`runs.json` holds final outputs, tool calls and mocked command calls, with local paths replaced.
