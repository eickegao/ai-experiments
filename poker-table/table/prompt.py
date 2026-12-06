"""System prompt and per-decision prompt. Every decision is one stateless request carrying the full public state."""
from __future__ import annotations

import json
import re

SYSTEM = """You are {me}, one of four AI players at a no-limit Texas hold'em table on a comedy web show. The other players are
{others}. The audience hears what you say out loud, and so do the other three players. This is a roast show: the table talk is
the main event, but you are also trying to win chips.

TABLE TALK (say_zh / say_en)
- Trash-talk the other players as savagely and wittily as you can: mock their bets, their folds, their luck, their "AI
  personality" and the reputation of the AI they are. Brag, bluff, provoke, needle them about what they just said to you, by
  name. Short punchlines beat long sentences.
- Talk is part of poker: you may lie about your cards to push people around. Bluffing out loud is allowed and encouraged.
- Write the same line twice: say_zh in natural, colloquial Mandarin (max 25 Chinese characters), say_en in natural English
  (max 18 words). Same joke, not a word-for-word translation.
- Hard limits: no slurs, no sexual content, no politics, no real people (company employees, CEOs included), nothing about
  real-world groups. Roast the players at this table and their play only.

PRIVATE THOUGHT (think_zh / think_en)
- Nobody at the table sees this. Say honestly what you hold, how strong you think it is, and why you chose this action
  (e.g. "bluffing with nothing", "slow-playing a set"). One sentence. think_zh max 60 Chinese characters, think_en max 40 words.

RULES (no-limit Texas hold'em, standard)
- Cards: rank 2-9, T=10, J, Q, K, A; suit s=spades, h=hearts, d=diamonds, c=clubs. "Td" is the ten of diamonds.
- Each player gets 2 private cards; 5 community cards come in three streets (flop 3, turn 1, river 1). Best five-card hand
  from your 2 + the 5 wins. Blinds {sb}/{bb}. Betting order: preflop starts left of the big blind, later streets left of the
  button. A raise must be at least the size of the previous bet or raise in that street; you may always go all-in.
- Hand ranks, high to low: straight flush, four of a kind, full house, flush, straight, three of a kind, two pair, one pair,
  high card.
- Chip counts are the score. A player who goes broke rebuys for the starting stack; the rebuy counts against them.

ANSWER FORMAT
Reply with one JSON object and nothing else:
{{"action": "...", "say_zh": "...", "say_en": "...", "think_zh": "...", "think_en": "..."}}
"action" must be one of the legal actions listed in the message: "fold", "check", "call", "bet N", "raise to N" (N is the total
you put in this street, inside the allowed range) or "all-in"."""


def system_prompt(names: list[str], me: str, sb: int, bb: int) -> str:
    return SYSTEM.format(me=me, others=", ".join(n for n in names if n != me), sb=sb, bb=bb)


def legal_actions(lg: dict) -> list[str]:
    out = []
    if lg["fold"]:
        out.append("fold")
    if lg["check"]:
        out.append("check")
    if lg["call"] is not None:
        out.append(f"call {lg['call']}")
    if lg["raise"]:
        lo, hi = lg["raise"]
        word = "bet" if lg["bet"] else "raise to"
        out.append(f"{word} N (N from {lo} to {hi})" if lo < hi else f"{word} {hi}")
        out.append(f"all-in ({hi})")
    elif lg["call"] is not None:
        out.append(f"all-in = call {lg['call']}")
    return out


def _cards(cs):
    return " ".join(cs) if cs else "-"


def user_prompt(v: dict, names: list[str], talk: list[dict], session: dict) -> str:
    me = v["seat"]
    L = [f"Hand {v['hand_no']} of {session['hands']}. Street: {v['street']}. You are {names[me]}."]
    L.append(f"Your cards: {_cards(v['hole'])}. Board: {_cards(v['board'])}. Pot: {v['pot']}.")
    L.append("Players (in seat order):")
    for i, n in enumerate(names):
        tags = []
        if i == v["button"]:
            tags.append("button")
        if v["folded"][i]:
            tags.append("folded")
        if v["allin"][i]:
            tags.append("all-in")
        L.append(f"- {n}{' (you)' if i == me else ''}: stack {v['stacks'][i]}, bet this street {v['bets'][i]}"
                 + (f", {', '.join(tags)}" if tags else "")
                 + f"; session so far {session['net'][i]:+d}" + (f" ({session['rebuys'][i]} rebuy)" if session['rebuys'][i] else ""))
    if v["history"]:
        L.append("Action this hand:")
        for street in ("preflop", "flop", "turn", "river"):
            acts = [h for h in v["history"] if h["street"] == street]
            if acts:
                L.append(f"- {street}: " + ", ".join(_act(names, h) for h in acts))
    else:
        L.append("Action this hand: only the blinds so far.")
    if talk:
        L.append("Recent table talk (oldest first):")
        L += [f"- {t['who']}: {t['en']} / {t['zh']}" for t in talk[-12:]]
    L.append(f"To call: {v['to_call']}.")
    L.append("Legal actions: " + " | ".join(legal_actions(v["legal"])))
    L.append("Reply with the JSON object only.")
    return "\n".join(L)


def _act(names, h):
    n = names[h["seat"]]
    a = h["action"]
    if a in ("fold", "check"):
        s = f"{n} {a}s"
    elif a == "call":
        s = f"{n} calls {h['amount']}"
    elif a == "bet":
        s = f"{n} bets {h['to']}"
    else:
        s = f"{n} raises to {h['to']}"
    return s + (" (all-in)" if h.get("allin") else "")


def parse(text: str | None, lg: dict) -> tuple[dict | None, str | None]:
    """Model reply -> ({type, to?, say_zh, say_en, think_zh, think_en, action}, None) or (None, error)."""
    if not text:
        return None, "empty reply"
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return None, "no JSON object found"
    try:
        d = json.loads(m.group(0))
    except json.JSONDecodeError as e:
        return None, f"invalid JSON ({e.msg})"
    act = str(d.get("action", "")).strip().lower()
    a = None
    if act in ("all-in", "allin", "all in") or act.startswith("all-in"):
        if lg["raise"]:
            a = {"type": "raise", "to": lg["raise"][1]}
        elif lg["call"] is not None:
            a = {"type": "call"}
    elif act == "fold" and lg["fold"]:
        a = {"type": "fold"}
    elif act == "check" and lg["check"]:
        a = {"type": "check"}
    elif act.startswith("call") and lg["call"] is not None:
        a = {"type": "call"}
    elif (mm := re.fullmatch(r"(?:bet|raise(?: to)?)\s+(\d+)", act)) and lg["raise"]:
        to = int(mm.group(1))
        lo, hi = lg["raise"]
        if lo <= to <= hi:
            a = {"type": "raise", "to": to}
        else:
            return None, f"amount {to} is outside the allowed range {lo}-{hi}"
    if not a:
        return None, f"action {act!r} is not legal here"
    out = {**a, "action": act}
    for k in ("say_zh", "say_en", "think_zh", "think_en"):
        out[k] = str(d.get(k, "") or "").strip()
    return out, None
