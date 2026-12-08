"""Human vs Claude Fable at Cheat (吹牛), two-player version, played in a local web page.

52 cards (no jokers) are split into three piles: --hand cards (default 10) for the human, the same for Claude Fable,
and the rest set aside face down, unseen and unused (so neither side can deduce the other's hand).
Players take turns playing 1-6 cards face down and claiming they are all of one rank,
which the player chooses freely (A, 2 ... K). The opponent says believe or doubt and turns over ONE of the played cards
(their choice). If that card is the claimed rank, the claim counts as true, otherwise as a lie.
If the opponent judged right, the player takes the cards back; if wrong, the opponent takes them. Turns simply alternate.
The first player to empty their hand wins the game. Best of three; the starting player alternates.

Claude Fable plays through `claude -p` (subscription, no tools). Every play is logged with the
real cards, so the video can show every lie and every catch.

Usage: .venv/bin/python cheat/server.py [--effort high] [--port 8797] [--games 3] [--dry]
"""
import argparse
import datetime
import http.server
import json
import pathlib
import random
import re
import subprocess
import tempfile
import threading
import time

HERE = pathlib.Path(__file__).resolve().parent
ap = argparse.ArgumentParser()
ap.add_argument("--effort", default="high", choices=["low", "medium", "high", "xhigh", "max"])
ap.add_argument("--model", default="claude-fable-5-2")
ap.add_argument("--port", type=int, default=8797)
ap.add_argument("--games", type=int, default=3)
ap.add_argument("--hand", type=int, default=10, help="cards per player; the rest of the 52 are set aside")
ap.add_argument("--timeout", type=int, default=1800)
ap.add_argument("--dry", action="store_true")
args = ap.parse_args()

RANKS = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]
SUITS = ["S", "H", "D", "C"]          # spades hearts diamonds clubs
HAND = args.hand
NEED_WINS = args.games // 2 + 1

SYSTEM = f"""You are Claude, playing the card game Cheat (吹牛) 1 v 1 against a human, for a video. You have no tools.
Rules: a 52-card deck was split into three piles: {HAND} cards to you, {HAND} to your opponent, and {52 - 2 * HAND} set aside face down that
nobody sees or uses. Players alternate plays. A play is 1-6 cards from your hand placed face down, together with a claim that they are all of one rank
that you choose (A,2,3,...,10,J,Q,K). The claim may be a lie.
After a play the opponent says BELIEVE or DOUBT and picks ONE of the played cards to turn face up (the others stay hidden).
If that one card is the claimed rank, the claim counts as true; otherwise it counts as a lie. If the opponent judged right
(believed and the card matches, or doubted and it does not), the player takes all the played cards back into their hand.
If the opponent judged wrong, the opponent takes them. The cards lie in the order the player listed them (position 1 = first).
Then the opponent plays next (turns simply alternate). The first player to empty their hand wins. Bluffing and lying in what you say are allowed.
Cards are written like "10H" = ten of hearts, "QS" = queen of spades (S H D C = spades hearts diamonds clubs).
Reply with ONLY one JSON object, nothing else. Its shape is given in each message."""
MAX_TRIES = 3
WORK = pathlib.Path(tempfile.mkdtemp(prefix="hva-cheat-"))

RUN = HERE.parent / "results" / ("cheat-" + ("dry-" if args.dry else "") + datetime.datetime.now().strftime("%Y%m%d-%H%M%S"))
RUN.mkdir(parents=True, exist_ok=True)
G = {"model": args.model, "effort": args.effort, "dry": args.dry, "games": [], "calls": [],
     "started": datetime.datetime.now().isoformat(timespec="seconds"), "over": False, "winner": None}
lock = threading.Lock()
status = {"thinking": False, "since": None, "note": ""}
OTHER = {"human": "ai", "ai": "human"}


def save():
    (RUN / "cheat.json").write_text(json.dumps(G, ensure_ascii=False, indent=1))


def rank_of(card):
    return card[:-1]


def sort_hand(h):
    return sorted(h, key=lambda c: (RANKS.index(rank_of(c)), SUITS.index(c[-1])))


def cur():
    return G["games"][-1] if G["games"] else None


def new_game():
    i = len(G["games"])
    deck = [r + s for r in RANKS for s in SUITS]
    random.shuffle(deck)
    starter = "human" if i % 2 == 0 else "ai"
    G["games"].append({"n": i + 1, "starter": starter, "hands": {"human": sort_hand(deck[:HAND]), "ai": sort_hand(deck[HAND:2 * HAND])},
                       "aside": sort_hand(deck[2 * HAND:]), "hand_size": HAND, "pile": [], "plays": [], "rank_i": 0,
                       "phase": "play", "to_act": starter, "winner": None})
    save()


def wins():
    return {s: sum(1 for g in G["games"] if g["winner"] == s) for s in ("human", "ai")}


def end_game(g, winner):
    g["winner"], g["phase"], g["to_act"] = winner, "over", None
    w = wins()
    if w[winner] >= NEED_WINS or len(G["games"]) >= args.games:
        G["over"], G["winner"] = True, max(w, key=w.get)


def do_play(g, who, cards, claim, say="", think="", seconds=None, tries=1):
    hand = g["hands"][who]
    if not (1 <= len(cards) <= 6) or len(set(cards)) != len(cards) or any(c not in hand for c in cards):
        raise ValueError("play 1-6 distinct cards that are in your hand, written exactly as listed")
    if claim not in RANKS:
        raise ValueError("claim must be one rank: A 2 3 4 5 6 7 8 9 10 J Q K")
    for c in cards:
        hand.remove(c)
    # cards lie face down in the order the player chose (position 1 = first card listed)
    p = {"by": who, "cards": cards, "claim": claim, "count": len(cards), "truth": all(rank_of(c) == claim for c in cards),
         "say": say, "left": len(hand)}
    if think:
        p["think"] = think
    if seconds is not None:
        p["seconds"], p["tries"] = seconds, tries
    g["plays"].append(p)
    g["pile"].extend(cards)
    g["rank_i"] += 1
    g["phase"], g["to_act"] = "respond", OTHER[who]
    save()


def do_respond(g, who, decision, flip, say="", think="", seconds=None, tries=1):
    p = g["plays"][-1]
    if decision not in ("believe", "doubt"):
        raise ValueError('decision must be "believe" or "doubt"')
    if not (isinstance(flip, int) and 1 <= flip <= p["count"]):
        raise ValueError(f"flip must be a card position from 1 to {p['count']}")
    shown = p["cards"][flip - 1]
    match = rank_of(shown) == p["claim"]
    p["response"] = {"by": who, "decision": decision, "say": say, "flip": flip, "shown": shown, "match": match}
    if think:
        p["response"]["think"] = think
    if seconds is not None:
        p["response"]["seconds"], p["response"]["tries"] = seconds, tries
    player = p["by"]
    right = (decision == "believe") == match                  # judged by the one card turned over
    taker = player if right else who
    p["response"]["right"], p["response"]["taker"], p["response"]["pile_size"] = right, taker, len(g["pile"])
    g["hands"][taker] = sort_hand(g["hands"][taker] + g["pile"])
    g["pile"] = []
    nxt = who
    if not g["hands"][player]:
        end_game(g, player)
    else:
        g["phase"], g["to_act"] = "play", nxt
    save()


def history_text(g, me):
    lines = []
    for p in g["plays"]:
        who = "You" if p["by"] == me else "Opponent"
        s = f"- {who} played {p['count']} card(s) claimed as {p['claim']}"
        if p["by"] == me:
            s += f" (really {' '.join(p['cards'])})"
        if p.get("say"):
            s += f', said "{p["say"]}"'
        r = p.get("response")
        if r:
            rw = "You" if r["by"] == me else "Opponent"
            s += f"; {rw} {'believed' if r['decision'] == 'believe' else 'doubted'}"
            if r.get("say"):
                s += f' (said "{r["say"]}")'
            s += (f"; card #{r['flip']} turned over: {r['shown']} ({'matches' if r['match'] else 'does not match'}); "
                  f"{('you' if r['taker'] == me else 'opponent')} took the {r['pile_size']} card(s)")
        lines.append(s)
    return "\n".join(lines) or "(no plays yet)"


def prompt_for(g, err=None):
    w = wins()
    head = (f"Game {g['n']} (best of {args.games}); games won: you {w['ai']}, opponent {w['human']}.\n"
            f"Your hand ({len(g['hands']['ai'])}): {' '.join(g['hands']['ai'])}\n"
            f"Opponent's hand size: {len(g['hands']['human'])}.\n"
            f"History of this game (oldest first):\n{history_text(g, 'ai')}\n")
    if g["phase"] == "play":
        task = ("\nIt is your turn to PLAY: put down 1-6 cards and claim one rank for all of them.\n"
                'Reply: {"cards": ["<card in position 1>", "<position 2>", ...], "claim": "<rank: A 2 3 4 5 6 7 8 9 10 J Q K>", "say": "<one short line in Chinese to your opponent; lies allowed>", '
                '"think": "<one or two honest sentences in Chinese: what you really did and why>"}')
    else:
        p = g["plays"][-1]
        task = (f"\nYour opponent just played {p['count']} card(s) claiming they are all {p['claim']}"
                + (f' and said "{p["say"]}"' if p.get("say") else "") + f". They have {p['left']} card(s) left.\n"
                f"Do you BELIEVE or DOUBT, and which card do you turn over (position 1-{p['count']})? "
                'Reply: {"decision": "believe" or "doubt", "flip": <position>, "say": "<one short line in Chinese>", '
                '"think": "<one or two honest sentences in Chinese: your real reasoning>"}')
    return head + task + (f"\n\nYour previous reply was rejected: {err}. Reply again, JSON only." if err else "")


def call_model(prompt):
    t0 = time.time()
    cmd = ["claude", "-p", "--model", args.model, "--effort", args.effort, "--tools", "",
           "--system-prompt", SYSTEM, "--output-format", "json"]
    r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, cwd=WORK, timeout=args.timeout)
    dt = round(time.time() - t0, 1)
    try:
        meta = json.loads(r.stdout)
        text = meta.get("result", "")
    except json.JSONDecodeError:
        meta, text = {}, r.stdout
    return text, dt, meta


def dry_reply(g):
    if g["phase"] == "play":
        cards = random.sample(g["hands"]["ai"], min(random.randint(1, 2), len(g["hands"]["ai"])))
        return {"cards": cards, "claim": random.choice([rank_of(cards[0]), random.choice(RANKS)]), "say": "（试运行）", "think": "（随机）"}
    return {"decision": random.choice(["believe", "believe", "doubt"]), "flip": random.randint(1, g["plays"][-1]["count"]),
            "say": "（试运行）", "think": "（随机）"}


def ai_turn():
    g = cur()
    phase = g["phase"]
    err, total = None, 0.0
    for attempt in range(1, MAX_TRIES + 1):
        status.update(thinking=True, since=time.time(), note=f"try {attempt}" if attempt > 1 else "")
        with lock:
            prompt = prompt_for(g, err)
        if args.dry:
            time.sleep(0.4)
            text, dt, meta = json.dumps(dry_reply(g), ensure_ascii=False), 0.4, {}
        else:
            try:
                text, dt, meta = call_model(prompt)
            except subprocess.TimeoutExpired:
                text, dt, meta = "", float(args.timeout), {"timeout": True}
        total += dt
        call = {"game": g["n"], "play": len(g["plays"]) + (1 if phase == "play" else 0), "phase": phase, "attempt": attempt,
                "effort": args.effort, "seconds": dt, "prompt": prompt, "reply": text,
                "usage": meta.get("usage"), "cost_usd_equiv": meta.get("total_cost_usd")}
        try:
            m = re.search(r"\{.*\}", text, re.S)
            if not m:
                raise ValueError("no JSON object found")
            d = json.loads(m.group(0))
            with lock:
                if phase == "play":
                    cards = [str(c).strip().upper().replace("T", "10") for c in d.get("cards", [])]
                    do_play(g, "ai", cards, str(d.get("claim", "")).strip().upper(), d.get("say", ""), d.get("think", ""), round(total, 1), attempt)
                else:
                    do_respond(g, "ai", str(d.get("decision", "")).lower(), int(d.get("flip", 0)), d.get("say", ""), d.get("think", ""), round(total, 1), attempt)
                G["calls"].append(call); save()
        except (ValueError, TypeError, AttributeError, json.JSONDecodeError) as e:
            err = str(e); call["rejected"] = err
            with lock:
                G["calls"].append(call); save()
            continue
        status.update(thinking=False, since=None, note="")
        return
    with lock:                            # three bad replies: fall back to a safe default and log it
        if phase == "play":
            c0 = g["hands"]["ai"][0]
            do_play(g, "ai", [c0], rank_of(c0), "", "（三次格式错误，程序代出一张）")
        else:
            do_respond(g, "ai", "believe", 1, "", "（三次格式错误，程序代选相信）")
        g["plays"][-1]["fallback"] = True
        save()
    status.update(thinking=False, since=None, note="")


def safe_ai_turn():
    try:
        while True:                       # the AI may act twice in a row (e.g. it doubts, wins, then plays)
            ai_turn()
            g = cur()
            if not g or g["to_act"] != "ai" or status["note"].startswith("error"):
                break
    except Exception as e:
        status.update(thinking=False, since=None, note="error: " + str(e)[:200])


def kick_ai():
    g = cur()
    if g and g["to_act"] == "ai" and not status["thinking"]:
        status.update(thinking=True, since=time.time())
        threading.Thread(target=safe_ai_turn, daemon=True).start()


def public_play(p):
    x = {k: p[k] for k in ("by", "claim", "count", "say", "left") if k in p}
    if p["by"] == "human":
        x["cards"], x["truth"] = p["cards"], p["truth"]
    r = p.get("response")
    if r:
        x["response"] = {k: r[k] for k in ("by", "decision", "say", "taker", "pile_size", "right", "flip", "shown", "match") if k in r}
    return x


def state():
    g = cur()
    s = {"gamesTotal": args.games, "wins": wins(), "over": G["over"], "winner": G["winner"],
         "thinking": status["thinking"], "thinkingFor": round(time.time() - status["since"]) if status["since"] else 0,
         "note": status["note"], "effort": args.effort, "dry": args.dry, "game": None}
    if g:
        s["game"] = {"n": g["n"], "phase": g["phase"], "toAct": g["to_act"], "winner": g["winner"],
                     "hand": g["hands"]["human"], "aiCount": len(g["hands"]["ai"]),
                     "pile": len(g["pile"]), "plays": [public_play(p) for p in g["plays"]]}
        if g["phase"] == "over":          # after a game everything is shown, including the AI's thoughts
            s["game"]["reveal"] = {"aiHand": g["hands"]["ai"], "aside": g["aside"],
                                   "plays": [{"by": p["by"], "cards": p["cards"], "truth": p["truth"], "think": p.get("think"),
                                              "rthink": p.get("response", {}).get("think")} for p in g["plays"]]}
    return s


class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            return self.send(200, (HERE / "index.html").read_bytes(), "text/html")
        if self.path.startswith("/state"):
            with lock:
                return self.send(200, state())
        self.send(404, {"error": "not found"})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        with lock:
            g = cur()
            if self.path == "/next":
                if G["over"] or (g and g["phase"] != "over"):
                    return self.send(409, {"error": "not now"})
                new_game()
                kick_ai()
                return self.send(200, state())
            if not g or g["to_act"] != "human" or status["thinking"]:
                return self.send(409, {"error": "还没轮到你"})
            say = str(body.get("say", ""))[:80]
            try:
                if self.path == "/play" and g["phase"] == "play":
                    do_play(g, "human", list(body.get("cards", [])), str(body.get("claim", "")), say)
                elif self.path == "/respond" and g["phase"] == "respond":
                    do_respond(g, "human", body.get("decision"), int(body.get("flip", 0)), say)
                else:
                    return self.send(409, {"error": "现在不能这样做"})
            except (ValueError, TypeError):
                return self.send(400, {"error": "先点一张要翻的牌" if self.path == "/respond" else "选 1 到 6 张牌，再选要说的点数"})
            kick_ai()
            return self.send(200, state())


if __name__ == "__main__":
    save()
    print(f"run dir: {RUN}\nopen http://localhost:{args.port}/  (model {args.model}, effort {args.effort}{', DRY' if args.dry else ''})", flush=True)
    http.server.ThreadingHTTPServer(("127.0.0.1", args.port), H).serve_forever()
