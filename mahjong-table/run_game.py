#!/usr/bin/env python3
"""Play one hand of mahjong with four LLMs that trash-talk each other.

  python3 run_game.py --dry-run                 # free: four random bots, no API keys
  python3 run_game.py --seed 7 --effort off     # the real thing (keys from the repo-root .env)

Seats East..North are a seeded shuffle of --players; East deals. Every decision is one stateless request. An invalid reply
gets one retry with the error; a second failure becomes a fallback (discard the drawn tile / pass) and is counted.
Output: results/<run-id>/hand_01.json (events, every prompt and raw reply, tokens, seconds, USD) and summary.md.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from table.engine import Hand, SEAT_WINDS  # noqa: E402
from table.players import make_player  # noqa: E402
from table.prices import call_cost  # noqa: E402
from table.prompt import NAME_PROMPT, label, legal_actions, parse, system_prompt, to_engine, user_prompt  # noqa: E402

DISPLAY = {"claude": "Claude", "openai": "GPT", "gemini": "Gemini", "deepseek": "DeepSeek"}


def load_env():
    env = HERE.parent / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            k, sep, v = line.partition("=")
            if sep and k.strip() and not k.startswith("#"):
                os.environ.setdefault(k.strip(), v.strip().strip('"'))


def choose_names(players, names, calls):
    """Before hand 1 every AI picks its own stage name (one request each, logged like the moves)."""
    nicks = []
    for i, p in enumerate(players):
        others = ", ".join(n for n in names if n != names[i])
        msgs = [{"role": "user", "content": NAME_PROMPT.format(vendor=names[i], others=others)}]
        nick = None
        for attempt in (1, 2):
            r = p.chat("You are a contestant on a comedy web show. Answer with JSON only.", msgs)
            m = re.search(r"\{.*\}", r.text or "", re.S)
            try:
                d = json.loads(m.group(0)) if m else None
            except json.JSONDecodeError:
                d = None
            at = datetime.fromisoformat(r.at) if r.at else None
            calls.append({"seat": i, "who": names[i], "kind": "name", "attempt": attempt, "prompt": msgs[-1]["content"],
                          "raw": r.text, "error": r.error, "seconds": round(r.seconds, 2), "usage": r.usage,
                          "usd": call_cost(p.model, r.usage, at), "at": r.at, "parsed": d})
            if d and d.get("name_zh") and d.get("name_en"):
                nick = {k: str(d.get(k, "")).strip() for k in ("name_zh", "name_en", "why_zh", "why_en")}
                break
        nicks.append(nick)
        print(f"  {names[i]:9s} name: {nick}", flush=True)
    return nicks


class Table:
    def __init__(self, players, names, log_calls, nicks=None):
        self.players, self.names, self.calls = players, names, log_calls
        self.nicks = nicks or [None] * 4
        self.labels = [label(self.nicks[i], names[i]) for i in range(4)]
        self.talk: list[dict] = []
        self.fallbacks = 0

    def fallback(self, kind, v):
        if kind == "claim":
            return {"type": "pass"}
        o = v["options"]
        return {"type": "discard", "tile": o["drawn"] if o.get("drawn") in v["hand"] else v["hand"][-1]}

    def decide(self, seat, kind, v):
        p, legal = self.players[seat], legal_actions(kind, v)
        if hasattr(p, "options"):
            p.options = legal
        sysp = system_prompt(self.labels, self.labels[seat])
        msgs = [{"role": "user", "content": user_prompt(kind, v, self.labels, self.talk, getattr(self, "hand_no", 1))}]
        answer = None
        for attempt in (1, 2):
            r = p.chat(sysp, msgs)
            at = datetime.fromisoformat(r.at) if r.at else None
            err = r.error
            if not err:
                answer, err = parse(r.text, legal)
            self.calls.append({"seat": seat, "who": self.names[seat], "kind": kind, "attempt": attempt,
                               "prompt": msgs[-1]["content"], "raw": r.text, "error": err, "seconds": round(r.seconds, 2),
                               "usage": r.usage, "usd": call_cost(p.model, r.usage, at), "at": r.at,
                               "parsed": answer})
            if answer:
                break
            msgs += [{"role": "assistant", "content": r.text or "(empty)"},
                     {"role": "user", "content": f"Invalid answer: {err}. Legal actions: {' | '.join(legal)}. "
                                                 "Reply with the JSON object only."}]
        if not answer:
            self.fallbacks += 1
            a = self.fallback(kind, v)
            a["fallback"] = True
            return a
        a = to_engine(answer)
        if a["type"] != "pass" and (a.get("say_zh") or a.get("say_en")):
            self.talk.append({"who": self.labels[seat], "action": answer["action"], "zh": a.get("say_zh", ""), "en": a.get("say_en", "")})
        print(f"  {self.names[seat]:9s} {answer['action']:12s} | {a.get('say_zh','')}", flush=True)
        return a


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--players", default="claude,openai,gemini,deepseek", help="comma list of player specs (kind[:model])")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--effort", default="off", help="off | low | medium | high (see table/players.py)")
    ap.add_argument("--dry-run", action="store_true", help="four random bots, no keys, no cost")
    ap.add_argument("--out", default=None, help="results subdirectory name (default: timestamp)")
    ap.add_argument("--names", action="store_true", help="before hand 1, let every AI pick its own stage name")
    ap.add_argument("--continue-from", default=None, help="results dir of the previous hand: keep its seats, scores and "
                    "table talk, deal to the next seat (dealer rotates), write hand_NN+1.json into --out")
    a = ap.parse_args()
    load_env()

    specs = a.players.split(",")
    random.Random(a.seed).shuffle(specs)
    prev = None
    if a.continue_from:
        pdir = HERE / "results" / a.continue_from
        prev = json.loads(sorted(pdir.glob("hand_*.json"))[-1].read_text())
        kinds = {v: k for k, v in DISPLAY.items()}
        specs = [f"{kinds[s['name']]}:{s['model']}" for s in prev["meta"]["seats"]]
    if a.dry_run:
        players = [make_player(f"random:{a.seed * 10 + i}") for i in range(4)]
        names = [DISPLAY.get(s.split(":")[0], s) for s in specs]
    else:
        players = [make_player(s, a.effort) for s in specs]
        names = [DISPLAY.get(s.split(":")[0], s) for s in specs]

    run_id = a.out or (("dry-" if a.dry_run else "") + datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S"))
    out = HERE / "results" / run_id
    out.mkdir(parents=True, exist_ok=True)
    calls: list[dict] = []
    nicks = prev["meta"].get("nicks") if prev else None
    if a.names and not prev:
        nicks = choose_names(players, names, calls)
    table = Table(players, names, calls, nicks)
    hand_no, dealer, scores = 1, 0, (0, 0, 0, 0)
    if prev:
        hand_no = prev["meta"].get("hand_no", 1) + 1
        dealer = (prev["meta"].get("dealer", 0) + 1) % 4
        scores = tuple(prev["result"]["scores"])
        table.talk = list(prev["talk"])
    table.hand_no = hand_no
    hand = Hand(seed=a.seed, dealer=dealer, start_scores=scores)
    print(f"hand {hand_no}, dealer {names[dealer]}, seats: " + ", ".join(f"{SEAT_WINDS[i]}={names[i]}" for i in range(4)), flush=True)
    t0 = datetime.now(timezone.utc)
    result = hand.play(table.decide)
    secs = (datetime.now(timezone.utc) - t0).total_seconds()

    per = {}
    for c in calls:
        d = per.setdefault(c["who"], {"calls": 0, "retries": 0, "usd": 0.0, "seconds": 0.0, "input": 0, "output": 0})
        d["calls"] += 1
        d["retries"] += c["attempt"] == 2
        d["usd"] += c["usd"] or 0
        d["seconds"] += c["seconds"]
        d["input"] += c["usage"].get("input", 0)
        d["output"] += c["usage"].get("output", 0)
    meta = {"hand_no": hand_no, "dealer": dealer, "continued_from": a.continue_from, "talk_carried": len(prev["talk"]) if prev else 0,
            "seed": a.seed, "dry_run": a.dry_run, "effort": a.effort, "started": t0.isoformat(timespec="seconds"),
            "seconds": round(secs, 1),
            "seats": [{"seat": i, "wind": SEAT_WINDS[i], "name": names[i], "model": players[i].model,
                       "vendor": players[i].vendor, "thinking_sent": getattr(players[i], "sent", "")} for i in range(4)],
            "nicks": table.nicks, "fallbacks": table.fallbacks, "per_player": per, "usd_total": round(sum(d["usd"] for d in per.values()), 4)}
    (out / f"hand_{hand_no:02d}.json").write_text(json.dumps({"meta": meta, "result": result, "events": hand.events,
                                                  "talk": table.talk, "calls": calls}, ensure_ascii=False, indent=1))
    write_summary(out, meta, result, table.talk[meta["talk_carried"]:], names)
    print(f"\nresult: {json.dumps(result, ensure_ascii=False)}\ncost: ${meta['usd_total']:.2f}, {secs:.0f}s, "
          f"fallbacks {table.fallbacks}\n-> {out}")


def write_summary(out, meta, result, talk, names):
    L = [f"# Hand {meta['hand_no']} (dealer {names[meta['dealer']]}, seed {meta['seed']}{', dry run' if meta['dry_run'] else ''})", ""]
    L += ["| Seat | Player | Model | Thinking sent | Calls | Retries | Tokens in/out | Seconds | USD |", "|---|---|---|---|---|---|---|---|---|"]
    for s in meta["seats"]:
        d = meta["per_player"].get(s["name"], {})
        L.append(f"| {s['wind']} | {s['name']} | `{s['model']}` | {s['thinking_sent']} | {d.get('calls', 0)} | {d.get('retries', 0)} | "
                 f"{d.get('input', 0)}/{d.get('output', 0)} | {d.get('seconds', 0):.0f} | {d.get('usd', 0):.3f} |")
    L += ["", f"Total cost USD {meta['usd_total']:.2f}, wall-clock {meta['seconds']:.0f} s, fallbacks {meta['fallbacks']}.", ""]
    if result["type"] == "win":
        how = "self-draw" if result["self_draw"] else f"on {names[result['from']]}'s discard"
        L.append(f"**Result:** {names[result['winner']]} wins {how} with {result['tile']}, {result['points']} points "
                 f"({', '.join(result['flags']) or 'plain'}). Hand: {' '.join(result['hand'])}.")
    else:
        L.append("**Result:** wall exhausted, no winner.")
    L.append("Scores: " + ", ".join(f"{names[i]} {v}" for i, v in enumerate(result["scores"])))
    L += ["", "## Table talk", ""] + [f"- **{t['who']}**: {t['zh']} / {t['en']}" for t in talk]
    (out / "summary.md").write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
