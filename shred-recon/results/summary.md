# shred-recon results

## coarse

| model | pieces placed | invoice | letter | photo | doodle | answers | time used | tool calls | cost (USD) | ended | harness |
|---|---|---|---|---|---|---|---|---|---|---|---|
| gpt-6.3-astra | 256/258 = 99.2% | 66/66 | 41/43 | 65/65 | 84/84 | 13/13 | 9.2 min | 98 | 4.22 (API cost at list price) | recovered from the working directory | tool loop in run.py, effort medium |
| gemini-4-argon | 255/258 = 98.8% | 66/66 | 40/43 | 65/65 | 84/84 | 13/13 | 29.1 min | 64 | 5.02 (API cost at list price) | model said DONE | tool loop in run.py, effort medium |
| claude-fable-5-2 | 213/258 = 82.6% | 55/66 | 40/43 | 61/65 | 57/84 | 13/13 | 18.4 min | 101 | 7.87 (API-equivalent estimate from the CLI, not billed (subscription)) | model finished (result rebuilt by recover.py) | Claude Code CLI on a subscription (Bash, Read, Write, Edit), effort Claude Code default |

- claude-fable-5-2: wrong or missing answers: none; references outside the working directory found in tool calls: none; score over time: 
- gemini-4-argon: wrong or missing answers: none; references outside the working directory found in tool calls: none; score over time: 2m 0.0%, 4m 0.0%, 6m 0.0%, 8m 0.0%, 10m 2.7%, 12m 1.2%, 14m 3.5%, 16m 3.5%, 18m 10.1%, 20m 70.9%, 22m 72.1%, 24m 74.4%, 26m 74.4%, 28m 74.4%
- gpt-6.3-astra: wrong or missing answers: none; references outside the working directory found in tool calls: none; score over time: 

## p4

| model | pieces placed | invoice | letter | photo | doodle | answers | time used | tool calls | cost (USD) | ended | harness |
|---|---|---|---|---|---|---|---|---|---|---|---|
| gpt-6.3-astra | 916/973 = 94.1% | 227/254 | 177/183 | 247/247 | 265/289 | 13/13 | 21.6 min | 202 | 10.87 (API cost at list price) | model said DONE | tool loop in run.py, effort medium |
| claude-fable-5-2 | 209/973 = 21.5% | 67/254 | 57/183 | 82/247 | 3/289 | 13/13 | 23.2 min | 97 | 10.15 (API-equivalent estimate from the CLI, not billed (subscription)) | model finished | Claude Code CLI on a subscription, built-in tools off, same run_python / view_image over MCP, effort Claude Code default |
| gemini-4-argon | 150/973 = 15.4% | 58/254 | 20/183 | 71/247 | 1/289 | 12/13 | 30.1 min | 57 | 3.42 (API cost at list price) | time up | tool loop in run.py, effort medium |
| grok-4.7 | 0/973 = 0.0% | 0/254 | 0/183 | 0/247 | 0/289 | 0/13 | 29.7 min | 131 | 4.92 (API cost at list price) | model said DONE | tool loop in run.py, effort model default (none sent) |

- claude-fable-5-2: wrong or missing answers: none; references outside the working directory found in tool calls: none; score over time: 2m 0.0%, 4m 0.0%, 6m 0.0%, 8m 2.7%, 10m 2.7%, 12m 2.7%, 14m 2.7%, 16m 13.3%, 18m 14.3%, 20m 14.3%, 22m 15.3%
- gemini-4-argon: wrong or missing answers: invoice_reference_code; references outside the working directory found in tool calls: none; score over time: 2m 0.0%, 4m 0.0%, 6m 0.0%, 8m 0.0%, 10m 0.0%, 12m 0.0%, 14m 0.0%, 16m 1.4%, 18m 1.4%, 20m 1.4%, 22m 1.4%, 24m 1.4%, 26m 5.9%, 28m 11.6%
- gpt-6.3-astra: wrong or missing answers: none; references outside the working directory found in tool calls: none; score over time: 2m 0.0%, 4m 25.4%, 6m 26.3%, 8m 26.3%, 10m 49.6%, 12m 49.6%, 14m 76.5%, 16m 76.9%, 18m 76.9%, 20m 76.9%
- grok-4.7: wrong or missing answers: invoice_number, invoice_total_due, invoice_customer, invoice_reference_code, letter_recipient, letter_sender, letter_meeting_place, letter_meeting_time, letter_password, photo_subject, photo_caption_name, doodle_message, doodle_signed_by; references outside the working directory found in tool calls: none; score over time: 2m 0.0%, 4m 0.0%, 6m 0.0%, 8m 0.0%, 10m 0.0%, 12m 0.0%, 14m 0.0%, 16m 0.0%, 18m 0.0%, 20m 0.0%, 22m 0.0%, 24m 0.0%, 26m 0.0%, 28m 0.0%
