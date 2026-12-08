"""Human vs Claude Fable at liar's dice (大话骰), 1 v 1, played in a local web page.

Each side rolls 5 dice that only it can see. Players take turns bidding "at least N dice
showing face F" across both cups, or calling the last bid. 1s are wild until someone bids
on 1s in that round. A raise needs a higher count, or the same count with a higher face
(face order 2 < 3 < 4 < 5 < 6 < 1). On a call, the bidder wins if the real count is at
least the bid, otherwise the caller wins. The starting player alternates; 10 rounds.

Both sides may say one line with each move; the opponent sees it (bluffing is the point).
Claude Fable plays through `claude -p` (subscription, no tools). Every bid is logged with
whether it was true at the time, so the video can show who lied and who got caught.

Usage: .venv/bin/python dice/server.py [--effort high] [--port 8795] [--rounds 10] [--dry]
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
ap.add_argument("--port", type=int, default=8795)
ap.add_argument("--rounds", type=int, default=10)
ap.add_argument("--timeout", type=int, default=1800)
ap.add_argument("--dry", action="store_true")
args = ap.parse_args()

N_DICE = 5
FACE_RANK = {2: 0, 3: 1, 4: 2, 5: 3, 6: 4, 1: 5}
SYSTEM = f"""You are Claude, playing liar's dice (大话骰) 1 v 1 against a human, for a video.
You have no tools. Rules: each player has {N_DICE} hidden dice. Players alternate. On your turn either
BID "at least N dice showing face F" counting BOTH players' dice, or CALL (开) the opponent's last bid.
1s are wild (count as any face) until someone bids on 1s in this round; after that 1s count only as 1s.
A bid must beat the last one: a higher count, or the same count with a higher face, where the face order is
2 < 3 < 4 < 5 < 6 < 1. Count must be between 1 and {2 * N_DICE}. You cannot call if there is no bid yet.
On a call all dice are shown: if the real count is >= the bid, the bidder wins the round, otherwise the caller wins.
Bluffing and lying in what you say are allowed and encouraged. Win as many rounds as you can.
Reply with ONLY one JSON object, nothing else:
{{"action": "bid" or "call", "count": <int, only for bid>, "face": <1-6, only for bid>,
 "say": "<one short line in Chinese said to your opponent; lies allowed>",
 "think": "<one or two honest sentences in Chinese: what you really believe and why>"}}"""
MAX_TRIES = 3
WORK = pathlib.Path(tempfile.mkdtemp(prefix="hva-dice-"))

RUN = HERE.parent / "results" / ("dice-" + ("dry-" if args.dry else "") + datetime.datetime.now().strftime("%Y%m%d-%H%M%S"))
RUN.mkdir(parents=True, exist_ok=True)
G = {"model": args.model, "effort": args.effort, "dry": args.dry, "rounds": [], "calls": [],
     "started": datetime.datetime.now().isoformat(timespec="seconds"), "over": False}
lock = threading.Lock()
status = {"thinking": False, "since": None, "note": ""}


def save():
    (RUN / "dice.json").write_text(json.dumps(G, ensure_ascii=False, indent=1))


def cur():
    return G["rounds"][-1] if G["rounds"] else None


def new_round():
    i = len(G["rounds"])
    G["rounds"].append({"n": i + 1, "starter": "human" if i % 2 == 0 else "ai",
                        "dice": {"human": sorted(random.randint(1, 6) for _ in range(N_DICE)),
                                 "ai": sorted(random.randint(1, 6) for _ in range(N_DICE))},
                        "moves": [], "ones_called": False, "result": None})
    save()


def to_move(r):
    if r["result"]:
        return None
    k = len(r["moves"])
    other = "ai" if r["starter"] == "human" else "human"
    return r["starter"] if k % 2 == 0 else other


def real_count(r, face, wild):
    allv = r["dice"]["human"] + r["dice"]["ai"]
    return sum(1 for v in allv if v == face or (wild and v == 1 and face != 1))


def check_move(r, who, action, count=None, face=None):
    last = next((m for m in reversed(r["moves"]) if m["action"] == "bid"), None)
    if action == "call":
        if not last:
            raise ValueError("there is no bid to call yet")
        return
    if action != "bid":
        raise ValueError("action must be bid or call")
    if not (isinstance(count, int) and isinstance(face, int) and 1 <= face <= 6 and 1 <= count <= 2 * N_DICE):
        raise ValueError(f"a bid needs an integer count 1-{2 * N_DICE} and face 1-6")
    if last and not (count > last["count"] or (count == last["count"] and FACE_RANK[face] > FACE_RANK[last["face"]])):
        raise ValueError(f"your bid must beat {last['count']} x {last['face']} (higher count, or same count with higher face; order 2<3<4<5<6<1)")


def apply_move(r, who, action, count=None, face=None, say="", think="", seconds=None, tries=1):
    m = {"by": who, "action": action, "say": say, "at": time.time()}
    if think:
        m["think"] = think
    if seconds is not None:
        m["seconds"], m["tries"] = seconds, tries
    if action == "bid":
        if face == 1:
            r["ones_called"] = True
        wild = not r["ones_called"]
        m.update(count=count, face=face, wild=wild, true=real_count(r, face, wild) >= count,
                 own=real_count({"dice": {"human": r["dice"][who], "ai": []}}, face, wild))
        r["moves"].append(m)
    else:
        last = next(x for x in reversed(r["moves"]) if x["action"] == "bid")
        actual = real_count(r, last["face"], last["wild"])
        r["moves"].append(m)
        winner = last["by"] if actual >= last["count"] else who
        r["result"] = {"winner": winner, "called": [last["count"], last["face"]], "actual": actual, "wild": last["wild"]}
        if len(G["rounds"]) >= args.rounds:
            G["over"] = True
    save()


def prompt_for(r, err=None):
    wins = {s: sum(1 for x in G["rounds"] if x["result"] and x["result"]["winner"] == s) for s in ("human", "ai")}
    lines = [f"Round {r['n']} of {args.rounds}. Score so far: you {wins['ai']}, opponent {wins['human']}.",
             f"Your dice: {' '.join(map(str, r['dice']['ai']))}",
             f"1s are {'NOT wild anymore (someone bid on 1s)' if r['ones_called'] else 'still wild'}.",
             "Moves this round:" if r["moves"] else "No moves yet this round; you open with a bid."]
    for m in r["moves"]:
        who = "You" if m["by"] == "ai" else "Opponent"
        what = f"bid {m['count']} x {m['face']}" if m["action"] == "bid" else "call"
        lines.append(f"- {who}: {what}" + (f'  (said: "{m["say"]}")' if m.get("say") else ""))
    if err:
        lines.append(f"\nYour previous reply was rejected: {err}. Reply again, JSON only.")
    return "\n".join(lines)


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


def ai_turn():
    r = cur()
    err, total = None, 0.0
    for attempt in range(1, MAX_TRIES + 1):
        status.update(thinking=True, since=time.time(), note=f"try {attempt}" if attempt > 1 else "")
        prompt = prompt_for(r, err)
        if args.dry:
            time.sleep(0.6)
            last = next((m for m in reversed(r["moves"]) if m["action"] == "bid"), None)
            if last and random.random() < 0.4:
                d = {"action": "call"}
            else:
                c = (last["count"] + 1) if last else 2
                d = {"action": "bid", "count": min(c, 10), "face": random.randint(2, 6)}
            d.update(say="（试运行）", think="（随机）")
            text, dt, meta = json.dumps(d, ensure_ascii=False), 0.6, {}
        else:
            try:
                text, dt, meta = call_model(prompt)
            except subprocess.TimeoutExpired:
                text, dt, meta = "", float(args.timeout), {"timeout": True}
        total += dt
        call = {"round": r["n"], "move": len(r["moves"]) + 1, "attempt": attempt, "effort": args.effort, "seconds": dt,
                "prompt": prompt, "reply": text, "usage": meta.get("usage"), "cost_usd_equiv": meta.get("total_cost_usd")}
        try:
            m = re.search(r"\{.*\}", text, re.S)
            if not m:
                raise ValueError("no JSON object found")
            d = json.loads(m.group(0))
            action = str(d.get("action", "")).lower()
            count = d.get("count"); face = d.get("face")
            count = int(count) if action == "bid" and count is not None else count
            face = int(face) if action == "bid" and face is not None else face
            with lock:
                check_move(r, "ai", action, count, face)
        except (ValueError, TypeError, json.JSONDecodeError) as e:
            err = str(e); call["rejected"] = err
            with lock:
                G["calls"].append(call); save()
            continue
        with lock:
            G["calls"].append(call)
            apply_move(r, "ai", action, count, face, d.get("say", ""), d.get("think", ""), round(total, 1), attempt)
        status.update(thinking=False, since=None, note="")
        return
    with lock:                       # three bad replies: the AI loses the round
        r["moves"].append({"by": "ai", "action": "forfeit"})
        r["result"] = {"winner": "human", "forfeit": True}
        if len(G["rounds"]) >= args.rounds:
            G["over"] = True
        save()
    status.update(thinking=False, since=None, note="")


def safe_ai_turn():
    try:
        ai_turn()
    except Exception as e:
        status.update(thinking=False, since=None, note="error: " + str(e)[:200])


def kick_ai():
    r = cur()
    if r and to_move(r) == "ai" and not status["thinking"]:
        status.update(thinking=True, since=time.time())
        threading.Thread(target=safe_ai_turn, daemon=True).start()


def public_round(r, reveal):
    moves = []
    for m in r["moves"]:
        x = {k: v for k, v in m.items() if k not in ("think", "true", "own", "wild", "at")}
        if reveal:
            x.update({k: m[k] for k in ("think", "true") if k in m})
        moves.append(x)
    out = {"n": r["n"], "starter": r["starter"], "moves": moves, "onesCalled": r["ones_called"], "result": r["result"],
           "humanDice": r["dice"]["human"]}
    if reveal:
        out["aiDice"] = r["dice"]["ai"]
    return out


def state():
    r = cur()
    wins = {s: sum(1 for x in G["rounds"] if x["result"] and x["result"].get("winner") == s) for s in ("human", "ai")}
    return {"rounds": args.rounds, "round": public_round(r, bool(r["result"])) if r else None,
            "history": [public_round(x, True) for x in G["rounds"][:-1]] if G["over"] is False else [public_round(x, True) for x in G["rounds"]],
            "toMove": to_move(r) if r else None, "over": G["over"], "wins": wins,
            "thinking": status["thinking"], "thinkingFor": round(time.time() - status["since"]) if status["since"] else 0,
            "note": status["note"], "effort": args.effort, "dry": args.dry}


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
            r = cur()
            if self.path == "/next":                       # start the first round or the next one
                if G["over"] or (r and not r["result"]):
                    return self.send(409, {"error": "not now"})
                new_round()
                kick_ai()
                return self.send(200, state())
            if self.path == "/move":
                if not r or to_move(r) != "human" or status["thinking"]:
                    return self.send(409, {"error": "还没轮到你"})
                action = body.get("action")
                try:
                    count = int(body["count"]) if action == "bid" else None
                    face = int(body["face"]) if action == "bid" else None
                    check_move(r, "human", action, count, face)
                except (ValueError, KeyError, TypeError) as e:
                    msg = str(e)
                    if "must beat" in msg:
                        msg = "要比上一口大：个数更多，或个数相同点数更大（2<3<4<5<6<1）"
                    elif "no bid" in msg:
                        msg = "还没人叫，不能开"
                    else:
                        msg = "个数 1–10，点数 1–6"
                    return self.send(400, {"error": msg})
                apply_move(r, "human", action, count, face, str(body.get("say", ""))[:80])
                kick_ai()
                return self.send(200, state())
        self.send(404, {"error": "not found"})


if __name__ == "__main__":
    save()
    print(f"run dir: {RUN}\nopen http://localhost:{args.port}/  (model {args.model}, effort {args.effort}{', DRY' if args.dry else ''})", flush=True)
    http.server.ThreadingHTTPServer(("127.0.0.1", args.port), H).serve_forever()
