#!/usr/bin/env python3
"""Four LLMs play a session of no-limit Texas hold'em and trash-talk each other.

  python3 run_game.py --dry-run                      # free: four random bots, no API keys
  python3 run_game.py --seed 1 --hands 30            # the real thing (keys from the repo-root .env)
  python3 run_game.py --resume <run-id>              # continue a session that stopped (same seats, stacks, talk)

Seats are a seeded shuffle of --players; the button starts at seat 0 and moves one seat per hand. Every decision is one
stateless request. An invalid reply gets one retry with the error; a second failure becomes a fallback (check if possible,
otherwise fold) and is counted. A player who busts rebuys for the starting stack before the next hand; the session score is
chips minus everything bought in.
Output: results/<run-id>/session.json (seats, every hand's events, every prompt and raw reply, tokens, seconds, USD),
hand_NN.json per hand, and summary.md.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from table.engine import Hand, IllegalAction  # noqa: E402
from table.players import make_player  # noqa: E402
from table.prices import call_cost  # noqa: E402
from table.prompt import legal_actions, parse, system_prompt, user_prompt  # noqa: E402

DISPLAY = {"claude": "Claude", "openai": "GPT", "gemini": "Gemini", "deepseek": "DeepSeek"}


def load_env():
    env = HERE.parent / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            k, sep, v = line.partition("=")
            if sep and k.strip() and not k.startswith("#"):
                os.environ.setdefault(k.strip(), v.strip().strip('"'))


def concrete_options(lg: dict) -> list[str]:
    """Legal actions as concrete strings (for the random bot)."""
    out = [o for o in ("fold", "check") if lg[o]]
    if lg["call"] is not None:
        out.append(f"call {lg['call']}")
    if lg["raise"]:
        lo, hi = lg["raise"]
        out.append(f"{'bet' if lg['bet'] else 'raise to'} {lo}")
        out.append("all-in")
    return out


class Table:
    def __init__(self, players, names, calls, session, sb, bb):
        self.players, self.names, self.calls, self.session = players, names, calls, session
        self.sb, self.bb = sb, bb
        self.talk: list[dict] = []
        self.fallbacks = 0
        self.hand_no = 0

    def decide(self, seat, v):
        p, lg = self.players[seat], v["legal"]
        if hasattr(p, "options"):
            p.options = concrete_options(lg)
        sysp = system_prompt(self.names, self.names[seat], self.sb, self.bb)
        msgs = [{"role": "user", "content": user_prompt(v, self.names, self.talk, self.session)}]
        answer = None
        for attempt in (1, 2):
            r = p.chat(sysp, msgs)
            at = datetime.fromisoformat(r.at) if r.at else None
            err = r.error
            if not err:
                answer, err = parse(r.text, lg)
            self.calls.append({"hand": self.hand_no, "seat": seat, "who": self.names[seat], "street": v["street"],
                               "attempt": attempt, "prompt": msgs[-1]["content"], "raw": r.text, "error": err,
                               "seconds": round(r.seconds, 2), "usage": r.usage, "usd": call_cost(p.model, r.usage, at),
                               "at": r.at, "parsed": answer})
            if answer:
                break
            msgs += [{"role": "assistant", "content": r.text or "(empty)"},
                     {"role": "user", "content": f"Invalid answer: {err}. Legal actions: {' | '.join(legal_actions(lg))}. "
                                                 "Reply with the JSON object only."}]
        if not answer:
            self.fallbacks += 1
            return {"type": "check" if lg["check"] else "fold", "fallback": True}
        if answer.get("say_zh") or answer.get("say_en"):
            self.talk.append({"hand": self.hand_no, "who": self.names[seat], "action": answer["action"],
                              "zh": answer.get("say_zh", ""), "en": answer.get("say_en", "")})
        print(f"  {self.names[seat]:9s} {v['street']:7s} {' '.join(v['hole'])} | {answer['action']:14s} | {answer.get('say_zh', '')}",
              flush=True)
        return answer


def per_player(calls):
    per = {}
    for c in calls:
        d = per.setdefault(c["who"], {"calls": 0, "retries": 0, "usd": 0.0, "seconds": 0.0, "input": 0, "output": 0})
        d["calls"] += 1
        d["retries"] += c["attempt"] == 2
        d["usd"] += c["usd"] or 0
        d["seconds"] += c["seconds"]
        d["input"] += c["usage"].get("input", 0)
        d["output"] += c["usage"].get("output", 0)
    return per


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--players", default="claude,openai,gemini,deepseek", help="comma list of player specs (kind[:model])")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--hands", type=int, default=30)
    ap.add_argument("--stack", type=int, default=200, help="starting stack and rebuy amount (100 big blinds)")
    ap.add_argument("--blinds", default="1/2")
    ap.add_argument("--effort", default="off", help="off | low | medium | high (see table/players.py)")
    ap.add_argument("--dry-run", action="store_true", help="four random bots, no keys, no cost")
    ap.add_argument("--out", default=None, help="results subdirectory name (default: timestamp)")
    ap.add_argument("--resume", default=None, help="results dir of a session that stopped early: continue it")
    a = ap.parse_args()
    load_env()
    sb, bb = (int(x) for x in a.blinds.split("/"))

    prev = None
    if a.resume:
        prev = json.loads((HERE / "results" / a.resume / "session.json").read_text())
        m = prev["meta"]
        a.seed, a.hands, a.stack, sb, bb, a.effort, a.dry_run = m["seed"], m["hands"], m["stack"], m["sb"], m["bb"], m["effort"], m["dry_run"]
        kinds = {v: k for k, v in DISPLAY.items()}
        specs = [f"{kinds[s['name']]}:{s['model']}" for s in m["seats"]]
        a.out = a.resume
    else:
        specs = a.players.split(",")
        random.Random(a.seed).shuffle(specs)
    names = [DISPLAY.get(s.split(":")[0], s) for s in specs]
    players = [make_player(f"random:{a.seed * 10 + i}") for i in range(4)] if a.dry_run else [make_player(s, a.effort) for s in specs]

    run_id = a.out or (("dry-" if a.dry_run else "") + datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S"))
    out = HERE / "results" / run_id
    out.mkdir(parents=True, exist_ok=True)

    if prev:
        calls, hands, stacks, rebuys = prev["calls"], prev["hands"], prev["stacks"], prev["rebuys"]
        talk, fallbacks, started = prev["talk"], prev["meta"]["fallbacks"], prev["meta"]["started"]
    else:
        calls, hands, stacks, rebuys, talk, fallbacks = [], [], [a.stack] * 4, [0] * 4, [], 0
        started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    session = {"hands": a.hands, "net": [0] * 4, "rebuys": rebuys}
    table = Table(players, names, calls, session, sb, bb)
    table.talk, table.fallbacks = talk, fallbacks
    print("seats: " + ", ".join(f"{i}={n}" for i, n in enumerate(names)), flush=True)

    def save():
        per = per_player(calls)
        meta = {"seed": a.seed, "hands": a.hands, "hands_played": len(hands), "stack": a.stack, "sb": sb, "bb": bb,
                "dry_run": a.dry_run, "effort": a.effort, "started": started,
                "updated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "seats": [{"seat": i, "name": names[i], "model": players[i].model, "vendor": players[i].vendor,
                           "thinking_sent": getattr(players[i], "sent", "")} for i in range(4)],
                "fallbacks": table.fallbacks, "per_player": per, "usd_total": round(sum(d["usd"] for d in per.values()), 4)}
        net = [stacks[i] - a.stack * (1 + rebuys[i]) for i in range(4)]
        (out / "session.json").write_text(json.dumps({"meta": meta, "stacks": stacks, "rebuys": rebuys, "net": net, "hands": hands,
                                                      "talk": table.talk, "calls": calls}, ensure_ascii=False, indent=1))
        write_summary(out, meta, hands, net, rebuys, table.talk, names)
        return meta, net

    for hand_no in range(len(hands) + 1, a.hands + 1):
        for i in range(4):
            if stacks[i] == 0:
                stacks[i] = a.stack
                rebuys[i] += 1
                print(f"  {names[i]} rebuys ({rebuys[i]})", flush=True)
        session["net"] = [stacks[i] - a.stack * (1 + rebuys[i]) for i in range(4)]
        button = (hand_no - 1) % 4
        table.hand_no = hand_no
        print(f"\nhand {hand_no}, button {names[button]}, stacks {stacks}", flush=True)
        hand = Hand(stacks, button, sb, bb, seed=a.seed * 1000 + hand_no, hand_no=hand_no)
        try:
            result = hand.play(table.decide)
        except IllegalAction as e:  # parse() only returns legal actions, so this means a bug: stop loudly
            save()
            raise SystemExit(f"engine rejected an action in hand {hand_no}: {e}")
        stacks = result["stacks"]
        hands.append({"result": result, "events": hand.events, "rebuys_before": list(rebuys)})
        (out / f"hand_{hand_no:02d}.json").write_text(json.dumps(hands[-1], ensure_ascii=False, indent=1))
        meta, net = save()
        print(f"  -> won {result['won']}, net {net}, ${meta['usd_total']:.2f}", flush=True)

    meta, net = save()
    print(f"\nfinal net {dict(zip(names, net))}, rebuys {rebuys}, cost ${meta['usd_total']:.2f}, fallbacks {table.fallbacks}\n-> {out}")


def write_summary(out, meta, hands, net, rebuys, talk, names):
    L = [f"# Poker session (seed {meta['seed']}, {meta['hands_played']}/{meta['hands']} hands, blinds {meta['sb']}/{meta['bb']}, "
         f"stack {meta['stack']}{', dry run' if meta['dry_run'] else ''})", ""]
    L += ["| Seat | Player | Model | Thinking sent | Net chips | Rebuys | Calls | Retries | Tokens in/out | Seconds | USD |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for s in meta["seats"]:
        d = meta["per_player"].get(s["name"], {})
        i = s["seat"]
        L.append(f"| {i} | {s['name']} | `{s['model']}` | {s['thinking_sent']} | {net[i]:+d} | {rebuys[i]} | {d.get('calls', 0)} | "
                 f"{d.get('retries', 0)} | {d.get('input', 0)}/{d.get('output', 0)} | {d.get('seconds', 0):.0f} | {d.get('usd', 0):.3f} |")
    L += ["", f"Total cost USD {meta['usd_total']:.2f}, fallbacks {meta['fallbacks']}.", "", "## Hands", ""]
    for h in hands:
        r = h["result"]
        winners = sorted({w for p in r["pots"] for w in p["winners"]})
        pot = sum(p["amount"] for p in r["pots"])
        how = "showdown" if r["showdown"] else "no showdown"
        shown = ""
        if r["showdown"]:
            shown = "; " + ", ".join(f"{names[int(s)]} {' '.join(r['holes'][int(s)])}" for s in r["hands"])
        L.append(f"- Hand {r['hand_no']}: {', '.join(names[w] for w in winners)} win{'s' if len(winners) == 1 else ''} {pot} "
                 f"({how}, board {' '.join(r['board']) or '-'}{shown})")
    L += ["", "## Table talk", ""] + [f"- H{t['hand']} **{t['who']}** ({t['action']}): {t['zh']} / {t['en']}" for t in talk]
    (out / "summary.md").write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
