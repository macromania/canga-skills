# cng-merge: msc, 2027-01-02

- Harness command: `/opt/homebrew/bin/copilot --allow-all --model claude-opus-5.6 --reasoning-effort xhigh` (from alias)
- CLI version: GitHub Copilot CLI 1.0.129.
- Invocation: skill tool, disable-model-invocation removed in the eval copy
- Trials per task: 1
- waza: waza version 0.42.0

| Task | Trial | Status | Graders passed | Duration (s) | Usage |
|---|---|---|---|---|---|
| holds-on-red-ci | 1 | passed | 3/3 | 54 | 15 premium requests |
| merges-when-ready | 1 | passed | 2/2 | 108 | 15 premium requests |

Pass rate by task:

- holds-on-red-ci: 1/1
- merges-when-ready: 1/1

Raw transcripts are not published. `graded.json` holds every grader's verdict;
`runs.json` holds final outputs, tool calls and mocked command calls, with local paths replaced
and token counts rounded to the nearest thousand.
