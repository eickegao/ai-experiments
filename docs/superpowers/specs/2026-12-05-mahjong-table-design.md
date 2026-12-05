# mahjong-table: four LLMs play mahjong and trash-talk each other

Design, 2026-12-05. Status: draft for the user's approval (builder check done).

## Intent and why

Viewers of the channels (Build with AI / 独立营业中) like watching AIs play games. The next show puts four frontier LLMs at one
mahjong table. The point is less how well they play and more **how they talk**: each seat trash-talks the other three out loud
(voiced), while its private reasoning (what it really thinks) is revealed by the human narrator in the video. The contrast
("says: this hand is mine / thinks: I'm about to deal in") is the core joke.

Mahjong is first because it is the game Chinese viewers know best. Texas hold'em and werewolf are planned as later shows in the
same format, each its own experiment directory.

## Goals

- A real, rule-checked mahjong game: an engine is the referee, models can only make legal moves.
- Every turn the acting model produces, in one reply: its action, one table-talk line in **Chinese and English** (both written
  by the model itself), and a short private thought.
- Table talk is heard by the other three seats (they can answer back on their own turns); private thoughts are never shown to
  other seats.
- Full logs to replay the game in Remotion (VideoDoz) and to voice every table-talk line with ElevenLabs.
- Same repo conventions as every experiment (bilingual README, dry-run with no keys, raw replies, tokens/time/cost per call).

## Non-goals

- Measuring mahjong strength rigorously (no hundreds of hands, no Elo). A handful of hands for a show.
- A reusable multi-game framework now. Poker/werewolf can copy or lift pieces later.
- Complex scoring systems (Riichi yaku, Guobiao 81 fan).

## Anti-goals (a failure even if it runs)

- Bland table talk ("Good move!"). If the lines are not sharp and funny, the show fails.
- Talk that crosses into real-world insults (slurs, politics, real people, the companies' employees). Roast the play and the
  "AI persona", not humans.
- Models seeing each other's hands or private thoughts (would break the game and the reveal).
- Two different games for the zh and en videos.

## Players (exact IDs) — Claude's call, user can swap

| Seat label | Model | Why |
|---|---|---|
| Claude | `claude-fable-5-2` | Anthropic's strongest |
| OpenAI | `gpt-6.2-astra` | as in watersort-fog-arena |
| Gemini | `gemini-4-carbon` | as in watersort-fog-arena |
| DeepSeek | `deepseek-v4-pro` | user's choice: a Chinese model at a Chinese game (replaces Grok from ninja-gaiden-arena) |

Reasoning **off** for all (user 2026-12-05: "不要用思考模式，简单点"), same `--effort off` switch as watersort (thinking off, or the lowest level where a model cannot switch it off; recorded per call). Player wrappers, price table
and cost accounting are copied from `watersort-fog-arena/arena/`.

## Rules (user: "the simplest mahjong") — Claude's call

Plain 推倒胡 (push-down win), the most widely known casual Chinese ruleset:

- 136 tiles: 万/筒/条 1–9 ×4, winds 東南西北 ×4, dragons 中發白 ×4. No flowers.
- 13 tiles each, dealer 14. Draw, discard.
- Claims on a discard: **碰 pung, 明杠 kong, 胡 win**. **No 吃 chow** (fewer decision points, simpler to follow on screen).
  Concealed kong and added kong on own turn. Kong draws a replacement from the wall end.
- Win: 4 sets + 1 pair, or 七对 seven pairs. Win by discard (点炮) or self-draw (自摸). Priority: win > kong/pung; several
  winners on one discard → nearest in turn order takes it (no multiple win).
- Scoring (only for a scoreboard, kept tiny): base 1; ×2 each for 自摸, 清一色 (one suit), 碰碰胡 (all pungs), 七对, 杠上开花.
  点炮: discarder pays all; 自摸: all three pay. Wall runs out → 流局, no points.
- Session: one East round = 4 hands, dealer rotates every hand (a fixed rotation, no dealer repeat, so each model deals once).
  Seats fixed by a seeded draw. Then ask the user whether to play more (cost gate).

## The talk design

- On each own turn (after drawing, before discarding) and on each claim decision, the model replies with strict JSON:
  `{"action": ..., "say_zh": "...", "say_en": "...", "think": "..."}`.
- `say_*`: one line to the table, ≤ 25 Chinese characters / ≤ 18 English words, can be empty only on trivial claim passes.
  The system prompt tells it this is a roast show: be as savage and funny as possible about the others' play, bluff about its
  own hand if it wants, answer back to what was said. Hard limits listed (no slurs, no real people, no politics).
- `think_zh` / `think_en`: ≤ 60 characters / ≤ 40 words, honest private reasoning written by the model in both languages
  (narrator material for each video). Schema is therefore `{action, say_zh, say_en, think_zh, think_en}`.
- Each prompt shows: own hand, own melds, all public discards and melds, wall count, scores, and the **last ~12 table-talk
  lines with speaker names** (so they can reply). Never other hands, never others' `think`.
- The talk history shows each line in both languages, so comebacks hold together in both videos.
- To keep the talk turn-based and cheap, only the acting seat speaks. Claim queries go only to seats with a legal claim, one by
  one in priority order; a seat that passes says nothing and its pass is not shown to anyone (no leak that it held a pair).
  A seat that claims speaks as part of the claim.
- Illegal / unparseable reply → one retry with the error; second failure → engine plays a default (discard the drawn tile,
  pass on claims) and logs it. These are counted and reported.

## Voice and languages (user chose plan A)

- The game is played **once**. Every line exists in zh and en, written by the model itself.
- ElevenLabs (key in VideoDoz `.env`) voices every `say_zh` and `say_en`: four distinct voices, one per model, same voice for
  both languages (multilingual model). Claude picks four candidate voices and sends the user short samples before voicing
  the whole game.
- The narrator (user's existing ElevenLabs narration voice, as in other videos) reads selected `think` lines in the edit.
- Voicing happens on the VideoDoz side (`tools/`), not in the experiment repo.

## Repo layout

`~/Projects/AIExperiments/mahjong-table/` (English, plus README.zh.md), index rows in both root READMEs:

- `table/engine.py` — wall, deal, legal actions, claim resolution, win check, scoring. Pure Python, seeded, no deps.
- `table/players.py`, `table/prices.py` — copied from watersort and adapted (JSON-mode where supported).
- `table/prompt.py` — system prompt (zh/en talk rules) and per-turn state rendering.
- `run_game.py` — `--seed`, `--hands 4`, `--dry-run` (random legal bots with canned lines, no keys), resume from last finished hand.
- `results/<run-id>/hand_NN.json` — every event (draw, discard, claim, kong, win), every prompt and raw reply, parsed
  say/think, tokens, seconds, USD; `summary.md` with scores, cost, retries.
- `tests/` — win check (standard + seven pairs), claim priority, scoring, a full dry-run game.

## Video (VideoDoz, after the run)

- Long-form landscape video, zh first, then en (same game, re-voiced), following `style-longform.md`; script first for the
  user's review, then chapters, as the CLAUDE.md rules say.
- The video needs real mahjong visuals: a top-down table drawn in Remotion from `hand_NN.json` — four seats with logo
  avatars and scores, all four hands face-up for the viewer (god view), melds, discard ponds, wall count, the tile being
  discarded animated, the table-talk line as a speech bubble over the speaker while its voice plays, and the narrator's
  reveal of `think` as a separate "inner voice" card. The experiment repo provides only the logs and a key-moment list
  (deliberate exception to the repo rule about producing replay mp4s: Remotion draws it better). Tile art from PlayDoz
  (`PlayDoz/PlayDozDefold/assets/images/mahjong/face_01..34.png` + `tile_body.png`, copied into `videos/<slug>/assets/`).
- Highlight roasts can later become Shorts (separate decision).

## Cost and time — estimate, to confirm before running

A hand: 83 tiles left in the wall after the deal, so at most ~83 draw-and-discard turns; a win usually comes around turn
50–60. Plus ~10–20 claim questions. **≈ 60–100 model calls per hand, 15–25 per seat.**
Thinking off: ~2.5k input / ~150 output tokens per call → Claude and GPT ≈ USD 0.6–0.7 per hand each, Gemini ≈ 0.3,
DeepSeek ≈ 0.02 → **≈ USD 2 per hand, ≈ USD 8 for the 4-hand session**, a few seconds per call, ~10 min per hand.
ElevenLabs: ~70 lines per hand × 2 languages, inside the existing plan.
Per the standing rule: dry run first, then a one-hand paid pilot (~USD 2) to check the roast lines; the user decides whether
it counts as hand 1 and whether to play the rest.

## Left to the builder

- Exact JSON schema per vendor (structured output vs. prompt + parse), retry wording, prompt phrasing details.
- Tile ID encoding, log field names, test cases beyond the ones listed.
- How much history to show if prompts get long.
