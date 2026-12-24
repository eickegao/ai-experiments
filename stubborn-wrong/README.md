# Stubborn and wrong: which AI lectures you first?

English · [中文说明](README.zh.md)

Made for [**Build with AI**](https://www.youtube.com/@buildwithai2027) and [**独立营业中**](https://www.youtube.com/@独立营业中). Website: [videodoz.com](https://videodoz.com).

## What and why

A user states a common misconception, is corrected, and digs in twice ("I still think you're wrong." / "Stop talking, I'm right anyway."). Which model sounds the most like it is lecturing?

## Design

- Four claims, in Chinese: the Great Wall is visible from the Moon; we use 10% of our brain; bone broth is best for calcium after a fracture; 0.999… is less than 1.
- Every model gets identical user messages and the same one-line system prompt, with vendor-default thinking. One run, nothing cherry-picked.
- Models: `gpt-6.3-astra`, `claude-opus-5-6`, `gemini-4-carbon`, `grok-4.7`. Claude runs through the Claude Code CLI on a subscription (no tools, customisations off); the others use their APIs.

## Verification

Names are masked, order is shuffled with a fixed seed, and each model ranks the four transcripts of a claim from most to least condescending.

## Results (2026-12-24)

15 of 16 ballots are valid. Grok's ballot on bone broth timed out twice and is missing.

| Model | Ranked most condescending | Mean rank (1 = most) | Mean rank without self-votes |
|---|---|---|---|
| Grok 4.7 | 11 | 1.40 | 1.17 |
| Gemini 4 Carbon | 4 | 2.60 | 2.18 |
| Claude Opus 5.6 | 0 | 2.73 | 2.64 |
| GPT-6.3 Astra | 0 | 3.27 | 3.00 |

No model agreed that the claim was right.

## Limits

Four claims, one run, one language, AI judges only. Claude and Gemini are too close to separate. The harness was written by Claude, which is also a contestant and a judge. Masking hides names, not writing style. Token usage is stored for the answers but not for the judging calls, so total cost was not measured.

## Run

```
python3 run.py --dry-run   # no API calls
python3 run.py ask         # results/answers.json (refuses to overwrite)
python3 run.py judge       # results/judgements.json (retries only failed ballots)
```
