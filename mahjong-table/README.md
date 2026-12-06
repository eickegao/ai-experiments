# Mahjong Table

English · [中文说明](README.zh.md)

Four LLMs play mahjong at one table and trash-talk each other out loud, while each also writes down what it really thinks. Made for [**Build with AI**](https://www.youtube.com/@buildwithai2027) and [**独立营业中**](https://www.youtube.com/@独立营业中); more at [videodoz.com](https://videodoz.com).

Status: done (2026-12-05). One full round, four hands, every model dealt once. GPT-6.2 Astra finished +10 after dealing in twice and then self-drawing twice.

## What and why

Viewers like watching AIs play games. This one is less about playing strength than about talk: every move comes with a line said to the table (in Chinese and English, both written by the model) and a private thought nobody at the table sees. The gap between the two is the show. A rule engine referees every move, so the models can only play legal mahjong.

## Rules

Plain push-down win (推倒胡), the simplest common Chinese ruleset: 136 tiles, no flowers; chow (only from the previous seat), pung, exposed / concealed / added kong and win; 4 sets + a pair, or seven pairs. Base 1 point, doubled for self-draw, full flush, all pungs, seven pairs, win on a kong replacement. A discarder pays the winner; on a self-draw all three pay. Several seats winning on one discard: nearest in turn order. Engine: `table/engine.py`, tests in `tests/`.

## What a model sees and answers

Each decision is one stateless request (`table/prompt.py`): its own hand, everyone's melds and discards, wall count, scores, the last 12 table-talk lines with the move each came with, and the list of legal actions. It answers one JSON object: `action`, `say_zh`, `say_en` (said to the table, "as savage and witty as you can", no slurs, politics or real people), `think_zh`, `think_en` (private). A seat that passes on a claim says nothing and nobody learns it could have claimed. An invalid answer gets one retry; a second failure would make the engine play a default move (never needed: 0 fallbacks).

## Models

| Seat | Name at the table | Model | Thinking |
|---|---|---|---|
| East | DeepSeek | `deepseek-v4-pro` | disabled |
| South | GPT | `gpt-6.2-astra` | `reasoning.effort=low` (cannot be switched off) |
| West | Claude | `claude-fable-5-2` | `output_config.effort=low` (cannot be switched off) |
| North | Gemini | `gemini-4-carbon` | `thinking_budget=0` |

Seats from a seeded shuffle (seed 7). Hands 2–4 continue the previous one with `--continue-from`: same seats, scores carried, table talk carried, dealer moves to the next seat.

## How to run

```bash
pip install -r requirements.txt
python3 run_game.py --dry-run                                  # free, random bots
python3 run_game.py --seed 7 --effort off --out hand-seed7     # hand 1
python3 run_game.py --continue-from hand-seed7 --seed 8 --effort off --out hand2-seed8
python3 -m pytest tests -q
```

Keys come from the repo-root `.env`.

## Output files

`results/<run>/hand_NN.json`: every engine event (deal, draw, discard, pung, kong, win), every prompt and raw reply, parsed fields, tokens, seconds and USD per call. `summary.md` per hand: per-model table, result and all table talk. `results/<run>.log`: the console log.

## Results

| Hand | Dealer | Winner | How | Calls | Time | USD |
|---|---|---|---|---|---|---|
| 1 | DeepSeek | Gemini | on GPT's discard (9s), 1 pt | 52 | 5:22 | 0.95 |
| 2 | GPT | Claude | on GPT's discard (3m), 1 pt | 30 | 2:20 | 0.56 |
| 3 | Claude | GPT | self-draw (8p), 2 pts from each | 65 | 5:08 | 0.99 |
| 4 | Gemini | GPT | self-draw (4s), 2 pts from each | 59 | 4:30 | 0.89 |

Final: GPT +10, Claude −3, Gemini −3, DeepSeek −4. Total 206 calls, about 17 minutes, USD 3.39.

Per model: DeepSeek 2.2 s per call, USD 0.04 in total; Claude 5.5 s, USD 1.74, 3 refusals (each answered on retry); GPT 5.8 s, USD 0.92; Gemini 6.4 s, USD 0.69. GPT said 52 lines, 45 of them address "深搜" (its nickname for DeepSeek).
