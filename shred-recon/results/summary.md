# shred-recon results

## coarse

| model | pieces placed | invoice | letter | photo | doodle | answers | time used | tool calls | cost (USD) | ended | harness |
|---|---|---|---|---|---|---|---|---|---|---|---|
| gpt-6.3-astra | 256/258 = 99.2% | 66/66 | 41/43 | 65/65 | 84/84 | 13/13 | 9.2 min | 98 | 4.22 (API cost at list price) | recovered from the working directory | tool loop in run.py, effort medium |
| gemini-4-argon | 218/258 = 84.5% | 66/66 | 3/43 | 65/65 | 84/84 | 13/13 | 29.1 min | 64 | 5.02 (API cost at list price) | model said DONE | tool loop in run.py, effort medium |
| claude-fable-5-2 | 213/258 = 82.6% | 55/66 | 40/43 | 61/65 | 57/84 | 13/13 | 18.4 min | 101 | 7.87 (API-equivalent estimate from the CLI, not billed (subscription)) | model finished (result rebuilt by recover.py) | Claude Code CLI on a subscription (Bash, Read, Write, Edit), effort Claude Code default |

- claude-fable-5-2: wrong or missing answers: none; references outside the working directory found in tool calls: none; score over time: 
- gemini-4-argon: wrong or missing answers: none; references outside the working directory found in tool calls: none; score over time: 2m 0.0%, 4m 0.0%, 6m 0.0%, 8m 0.0%, 10m 2.7%, 12m 1.2%, 14m 3.5%, 16m 3.5%, 18m 10.1%, 20m 70.9%, 22m 72.1%, 24m 74.4%, 26m 74.4%, 28m 74.4%
- gpt-6.3-astra: wrong or missing answers: none; references outside the working directory found in tool calls: none; score over time: 
