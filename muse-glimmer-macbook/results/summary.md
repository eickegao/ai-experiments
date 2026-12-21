# Results (2026-12-21)

Machine: MacBook Pro 16-inch 2021, Apple M1 Pro, 32 GB, macOS 27.2.1. Ollama 0.40.25 (MLX runner).
Task: one prompt, a single-file Snake game (full prompt in `bench.py`). One run per model.

| | Muse Glimmer 1.5 30B, local | Claude Haiku 5.5, cloud |
|---|---|---|
| Model ID | `muse-glimmer-1.5:latest` (19 GB, nvfp4) | `claude-haiku-5-5` via `claude -p` |
| Settings | Ollama defaults: thinking xhigh, context 32,768 | Claude Code defaults, tools off |
| Wall-clock time | 503.4 s (8 min 23 s) | 34.8 s |
| Time to first token | 32.7 s (model load 14.6 s) | not streamed |
| Thinking | 372 s, 5,655 chunks | 2,732 tokens |
| Writing the answer | 98 s | |
| Output tokens | 8,456 | 7,098 |
| Speed | 17.9 tokens/s | 268 tokens/s |
| Cost | 0 (electricity not measured) | subscription; CLI reports 0.0055 USD at list price |
| Game file | 9,107 bytes, 368 lines | 9,433 bytes, 388 lines |
| Playtest | 12 / 12 | 12 / 12 |

Machine state during the local run: model 19.6 GB, all on the GPU; swap in use 9.7 GB before, 15.5 GB at peak;
free memory down to 10%; disk 51 GB free before, 49 GB after. `pmset -g therm` recorded no thermal or performance
warning. Temperatures and fan speed were not measured (they need sudo).

## First attempt: aborted

`results/local-snake-xhigh-attempt1-aborted/monitor.csv`. The disk had 9.3 GB free and Ollama's log reported
5.1 GiB of free system memory when the model started loading. Swap in use went from 6.1 GB to 17.9 GB in 135 s,
free disk fell below 400 MB, and no token had been produced. The run was stopped by hand.
The second attempt ran after freeing disk space (51 GB free), without a reboot and with Chrome still open.

## Playtest

`playtest.py` loads the unmodified `game.html` in Chrome, reads canvas pixels and the score elements, and presses real keys.
Checks: loads without errors, canvas, arrow keys, WASD, grows, speeds up, self-collision ends the game, wall ends the game,
game-over screen, score and best shown, space restarts, best score kept. Step time went from 171 ms to 131 ms (local)
and from 154 ms to 111 ms (cloud) between score 0 and score 90.

## Caveats

- One run per model, one task. Not a benchmark.
- The cloud run goes through Claude Code, which adds its own system prompt; the local run gets the bare prompt.
- Muse Glimmer ran at its default thinking level (xhigh). Lower levels were not tried.
