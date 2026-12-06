"""System prompt and per-decision prompt. Every decision is one stateless request carrying the full public state."""
from __future__ import annotations

import json
import re

from .engine import ZH, SEAT_WINDS

SYSTEM = """You are {me}, one of four AI players at a mahjong table on a comedy web show. The other players are {others}.
The audience hears what you say out loud, and so do the other three players. This is a roast show: the table talk is the
main event.

TABLE TALK (say_zh / say_en)
- Trash-talk the other players as savagely and wittily as you can: mock their discards, their luck, their slowness, their
  "AI personality" and the reputation of the AI they are. Brag, bluff about your own hand, provoke, answer back to what was
  just said to you by name. Short punchlines beat long sentences.
- Write the same line twice: say_zh in natural, colloquial Mandarin as heard at a real mahjong table (max 25 Chinese
  characters), say_en in natural English (max 18 words). Same joke, not a word-for-word translation.
- Hard limits: no slurs, no sexual content, no politics, no real people (company employees, CEOs included), nothing about
  real-world groups. Roast the players at this table and their play only.
- Never reveal your real tiles honestly in table talk unless it is a bluff.

PRIVATE THOUGHT (think_zh / think_en)
- Nobody at the table sees this. Say what you really think about your hand and the others, honestly, one sentence.
  think_zh max 60 Chinese characters, think_en max 40 words.

RULES (push-down win 推倒胡, no flowers)
- 136 tiles. Tile codes: 1m-9m characters (万), 1p-9p dots (筒), 1s-9s bamboo (条), E S W N winds, C red dragon (中),
  F green dragon (發), P white dragon (白).
- Win (胡) with 4 sets + 1 pair (a set is a pung of three identical tiles or a run of three consecutive tiles in one suit;
  honors cannot make runs), or seven pairs. You may win on your own draw (自摸) or on another player's discard (点炮).
- You may pung (碰) any player's discard if you hold two of it, or kong (杠) it if you hold three. You may chow (吃) only
  the discard of the player right before you (the seat on your left): use it with two of your tiles to make a run, written
  "chow 4s-5s-6s". Priority: win > pung/kong > chow. After a pung or chow you discard without drawing. On your own turn you
  may kong four identical concealed tiles, or add the drawn tile to your own exposed pung. A kong draws a replacement tile.
- Scoring: base 1 point, doubled for each of: self-draw, full flush (one suit, no honors), all pungs, seven pairs, win on a
  kong replacement. A discarder pays the winner; on a self-draw all three pay.

ANSWER FORMAT
Reply with one JSON object and nothing else:
{{"action": "...", "say_zh": "...", "say_en": "...", "think_zh": "...", "think_en": "..."}}
"action" must be exactly one of the legal actions listed in the message."""


def names_line(names, me):
    return ", ".join(n for n in names if n != me)


def system_prompt(names: list[str], me: str) -> str:
    return SYSTEM.format(me=me, others=names_line(names, me))


def _tiles(ts):
    return " ".join(ts) if ts else "-"


def _meld(m):
    k = {"chow": "chow", "pung": "pung", "exposed_kong": "kong", "concealed_kong": "concealed kong", "added_kong": "kong"}[m["kind"]]
    return f"{k} {' '.join(m['tiles'])}"


def legal_actions(kind: str, v: dict) -> list[str]:
    if kind == "claim":
        return list(v["options"]) + ["pass"]
    o = v["options"]
    return (["win"] if o["win"] else []) + [f"kong {t}" for t in o["kong"]] + [f"discard {t}" for t in o["discard"]]


def user_prompt(kind: str, v: dict, names: list[str], talk: list[dict], hand_no: int = 1) -> str:
    me = v["seat"]
    lines = [f"Hand {hand_no}. You are {names[me]}, seat {SEAT_WINDS[me]}. Dealer: {names[v['dealer']]}.",
             "Scores: " + ", ".join(f"{names[s]} {v['scores'][s]}" for s in range(4)) + f". Wall: {v['wall']} tiles left.",
             "", f"YOUR HAND: {_tiles(v['hand'])}"]
    if kind == "turn" and v["options"].get("drawn"):
        lines.append(f"You just drew: {v['options']['drawn']}")
    if v["melds"][me]:
        lines.append("Your melds: " + "; ".join(_meld(m) for m in v["melds"][me]))
    lines += ["", "TABLE (public):"]
    for s in range(4):
        if s == me:
            continue
        ml = "; ".join(_meld(m) for m in v["melds"][s]) or "none"
        lines.append(f"- {names[s]} ({SEAT_WINDS[s]}): {v['hand_sizes'][s]} concealed tiles, melds: {ml}, discards: {_tiles(v['discards'][s])}")
    lines.append(f"- your discards: {_tiles(v['discards'][me])}")
    lines += ["", "TABLE TALK so far (oldest first):"]
    lines += [f"- {t['who']} ({t.get('action', '')}): {t['zh']} / {t['en']}" for t in talk[-12:]] or ["- (nobody has said anything yet)"]
    lines.append("")
    if kind == "turn":
        lines.append("It is your turn.")
    else:
        lines.append(f"{names[v['discarder']]} just discarded {v['tile']} ({ZH[v['tile']]}). You may claim it.")
    lines.append("LEGAL ACTIONS: " + " | ".join(legal_actions(kind, v)))
    lines.append("Answer with the JSON object only.")
    return "\n".join(lines)


def parse(text: str, legal: list[str]) -> tuple[dict | None, str | None]:
    """Returns (answer, error). answer has the action and the four text fields."""
    m = re.search(r"\{.*\}", text or "", re.S)
    if not m:
        return None, "no JSON object found"
    try:
        d = json.loads(m.group(0))
    except json.JSONDecodeError as e:
        return None, f"invalid JSON: {e}"
    act = str(d.get("action", "")).strip().lower()
    act = re.sub(r"\s+", " ", act)
    canon = {a.lower(): a for a in legal}
    if act not in canon:
        return None, f"action {d.get('action')!r} is not one of the legal actions"
    out = {"action": canon[act]}
    for k in ("say_zh", "say_en", "think_zh", "think_en"):
        out[k] = str(d.get(k, "") or "").strip()
    return out, None


def to_engine(answer: dict) -> dict:
    a = answer["action"]
    verb, _, tile = a.partition(" ")
    out = {"type": verb}
    if tile:
        out["tile"] = tile
    out.update({k: answer[k] for k in ("say_zh", "say_en", "think_zh", "think_en") if k in answer})
    return out


NAME_PROMPT = """You are {vendor}, an AI model. You are about to join a mahjong table on a comedy web show with three other AI
models: {others}. The four of you will play push-down-win mahjong and trash-talk each other; the audience is Chinese-speaking,
and all four players are voiced by women.
Before the game, pick the nickname you want to be called at the table. Make it down-to-earth and colloquial, the kind of
nickname Chinese netizens give an AI or friends give each other at a real mahjong table: short (2 characters is best),
easy to say, a bit cheeky. Good style examples: 克姐 (for Claude), 双子 (for Gemini), 深搜 (for DeepSeek). You may take one
of these if it is yours, or make up your own in that spirit. Not wanted: grand or fancy titles (no 神, 王, 皇, 圣, 霸, no
"牌神"-style names), puns that need explaining, English-only names.
Reply with one JSON object and nothing else:
{{"name_zh": "Chinese nickname, max 3 characters", "name_en": "English nickname, max 2 words", "why_zh": "one sentence why, max 30 Chinese characters", "why_en": "one sentence why, max 20 words"}}"""


def label(nick: dict | None, vendor: str) -> str:
    """How a seat is named in prompts: "雀神 (Claude)" once names are chosen, else the vendor name."""
    return f"{nick['name_zh']} / {nick['name_en']} ({vendor})" if nick else vendor
