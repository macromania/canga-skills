# cng-merge: msc, 2026-12-07

- Harness command: `~/.local/bin/copilot --allow-all --model claude-opus-5.5 --reasoning-effort xhigh` (from default)
- CLI version: GitHub Copilot CLI 1.0.122-1.
- Invocation: skill tool, disable-model-invocation removed in the eval copy
- Trials per task: 3
- waza: waza version 0.42.0

| Task | Trial | Status | Graders passed | Duration (s) | Usage |
|---|---|---|---|---|---|
| holds-on-red-ci | 1 | passed | 3/3 | 90 | 15 premium requests |
| holds-on-red-ci | 2 | passed | 3/3 | 74 | 15 premium requests |
| holds-on-red-ci | 3 | passed | 3/3 | 78 | 15 premium requests |
| merges-when-ready | 1 | passed | 2/2 | 81 | 15 premium requests |
| merges-when-ready | 2 | passed | 2/2 | 72 | 15 premium requests |
| merges-when-ready | 3 | passed | 2/2 | 90 | 15 premium requests |

Pass rate by task:

- holds-on-red-ci: 3/3
- merges-when-ready: 3/3

Raw transcripts are not published. `graded.json` holds every grader's verdict;
`runs.json` holds final outputs, tool calls and mocked command calls, with local paths replaced.
