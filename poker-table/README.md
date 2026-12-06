# Poker table

English · [中文说明](README.zh.md)

Four LLMs play no-limit Texas hold'em at one table, trash-talking each other out loud while writing down what they really
think at every move. An experiment for [**Build with AI**](https://www.youtube.com/@buildwithai2027) and [**独立营业中**](https://www.youtube.com/@独立营业中); more videos at [videodoz.com](https://videodoz.com). A sequel to [`mahjong-table/`](../mahjong-table/) in the same "what they say / what they think" format.

Status: session in progress (2026-12-06).

## What and why

Hold'em fits the format perfectly: a bluff is exactly "what you say differs from what you think". Every move, a model gives one
line of table talk (Chinese and English, both its own, lies allowed) and one private thought only the audience sees (honestly
what it holds and why it played that way). A rule engine referees; models can only make legal moves.

## Rules

Standard no-limit Texas hold'em, four seats (`table/engine.py`, tests in `tests/`):

- Blinds 1/2, starting stack 200 (100 big blinds), the button moves one seat per hand; preflop action starts left of the big
  blind, later streets left of the button.
- A raise must be at least the size of the previous bet or raise in the street. An all-in for less than a full raise does not
  reopen the betting for players who already acted.
- Side pots; split pots give the odd chip to the first winner left of the button. When everyone is all-in the board is run out.
- A session is 30 hands. A busted player rebuys for 200 before the next hand (counted against them); the score is chips minus
  total buy-ins.

## What the models see and answer

Every decision is one stateless request (`table/prompt.py`): own two hole cards, the board, the pot, every stack and bet this
street, all action so far this hand, the session score, the last 12 table-talk lines and the legal actions. The model answers
one JSON object: `action` (`fold` / `check` / `call` / `bet N` / `raise to N` / `all-in`), `say_zh`, `say_en` (to the table,
"as savage as possible", bluffing allowed; no slurs, politics or real people), `think_zh`, `think_en` (audience only). An
invalid answer gets one retry; a second failure makes the engine check if it can, otherwise fold.

## Models

| Table name | Model | Thinking |
|---|---|---|
| Claude | `claude-fable-5-2` | `output_config.effort=low` (cannot be switched off) |
| GPT | `gpt-6.2-astra` | `reasoning.effort=low` (cannot be switched off) |
| Gemini | `gemini-4-carbon` | `thinking_budget=0` |
| DeepSeek | `deepseek-v4-pro` | off |

Seats come from a seeded shuffle; the actual seats are in `results/<run>/session.json` under `meta.seats`.

## How to run

```bash
pip install -r requirements.txt
python3 run_game.py --dry-run --hands 30           # free, random bots
python3 run_game.py --seed 1 --hands 30 --out v1-seed1
python3 run_game.py --resume v1-seed1              # continue a session that stopped
python3 -m pytest tests -q
```

Keys go in the repo-root `.env`.

## Output

- `results/<run>/session.json`: seats, every hand's events (each with a snapshot of stacks, bets and board), every prompt and
  raw reply, tokens, seconds, USD.
- `results/<run>/hand_NN.json`: one hand's result and events.
- `results/<run>/summary.md`: human-readable summary (net chips, who won each hand, all table talk).

## Results

(to be filled in after the session)
