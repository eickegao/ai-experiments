# mahjong-table Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Steps use checkbox (`- [ ]`) syntax.

**Goal:** One rule-checked hand of 推倒胡 mahjong played by four LLMs that trash-talk in zh+en, fully logged for a Remotion replay.

**Architecture:** Pure-Python engine (referee) + stateless per-decision prompts (full public state + recent table talk in one user message) + vendor wrappers copied from watersort-fog-arena.

**Tech Stack:** Python 3, anthropic / openai / google-genai SDKs, pytest.

**Spec:** `docs/superpowers/specs/2026-12-05-mahjong-table-design.md`

## Global Constraints
- Models: `claude-fable-5-2`, `gpt-6.2-astra`, `gemini-4-carbon`, `deepseek-v4-pro`; `--effort off` (Claude/GPT fall back to `low`).
- Rules: 136 tiles, no flowers, no chow; pung / exposed kong / concealed kong / added kong / win; 4 sets+pair or seven pairs.
- Reply JSON: `{action, say_zh, say_en, think_zh, think_en}`; say ≤25 zh chars / ≤18 en words; think ≤60 zh chars / ≤40 en words.
- One hand. Dry run (`--dry-run`) needs no keys. Repo text English; README.zh.md mirror.

## Review Focus
- Wall exhausted → draw (流局), log ends cleanly. Test: `test_exhaustive_draw`.
- Two seats can win on one discard → nearest in turn order wins. Test: `test_win_priority_nearest`.
- Win beats pung on the same discard. Test: `test_win_beats_pung`.
- Model replies with an illegal discard twice → engine discards the drawn tile, logged as fallback. Test: `test_fallback_after_two_bad_replies`.
- Passing claimants never appear in the talk history. Test: `test_pass_not_in_history`.

---

### Task 1: Engine
**Files:** Create `mahjong-table/table/engine.py`, `mahjong-table/tests/test_engine.py`
**Produces:** tiles as strings `"1m".."9m","1p".."9p","1s".."9s","E","S","W","N","C","F","P"` (C=中 F=發 P=白);
`is_win(tiles: list[str]) -> bool`; `score(win_info) -> int`; `class Hand(seed, dealer)` with `.hands[4]`, `.melds[4]`, `.discards[4]`, `.wall`, `.events: list[dict]`, and a step API driven by the runner: `legal_discards(seat)`, `self_kong_options(seat)`, `can_self_win(seat)`, `claim_options(seat, tile) -> list["win"|"kong"|"pung"]`.
- [ ] Tests: standard win, seven pairs, non-win; scoring multipliers (自摸 ×2, 清一色 ×2, 碰碰胡 ×2, 七对 ×2, 杠上开花 ×2); review-focus engine tests.
- [ ] Implement, run `pytest mahjong-table/tests -q` → pass. Commit.

### Task 2: Prompt, players, runner, dry run
**Files:** Create `mahjong-table/table/{prompt.py,players.py,prices.py}`, `mahjong-table/run_game.py`, `tests/test_runner.py`, `requirements.txt`
- players/prices copied from watersort (Gemini prices doubled from 2026-12-01: 4.00/0.20/20.00); RandomPlayer returns valid JSON with canned lines.
- prompt: system prompt = roast-show rules + hard limits + JSON schema; user message = own hand, melds, all discards, wall count, last 12 talk lines (both languages), the question (discard which / claim or pass).
- run_game: `--seed`, `--dry-run`, `--effort off`, writes `results/<run-id>/hand_01.json` (every event, prompt, raw reply, parsed fields, tokens, seconds, USD) + `summary.md`.
- [ ] Tests: fallback and pass-not-in-history; full dry-run hand completes. Commit.

### Task 3: Docs and the real hand
- [ ] README.md / README.zh.md, root index rows. Commit.
- [ ] Run one paid hand (user approved 2026-12-05). Report cost, winner, best lines to the user in Chinese.
