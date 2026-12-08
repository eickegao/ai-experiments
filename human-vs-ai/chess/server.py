"""Human vs Claude Fable at chess, played in a local web page.

The human plays White by clicking on the board; Claude Fable plays Black through the
Claude Code CLI (`claude -p`, the user's subscription, no tools at all). Every AI reply
must be JSON with a move in SAN, a line said to the opponent and a private thought.
Illegal or unparsable moves are sent back with the reason; three misses on one move
lose the game. Everything (prompts, raw replies, timings) is written to
results/<run>/game.json after every ply.

Usage: .venv/bin/python chess/server.py [--effort max] [--port 8790] [--dry]
Then open http://localhost:8790/
--dry plays random legal moves for Black and never calls the model.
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

import chess

HERE = pathlib.Path(__file__).resolve().parent
ap = argparse.ArgumentParser()
ap.add_argument("--effort", default="max", choices=["low", "medium", "high", "xhigh", "max"])
ap.add_argument("--model", default="claude-fable-5-2")
ap.add_argument("--port", type=int, default=8790)
ap.add_argument("--dry", action="store_true")
ap.add_argument("--resume", help="results/<run> directory to continue")
ap.add_argument("--timeout", type=int, default=1800, help="seconds per model call")
args = ap.parse_args()

SYSTEM = """You are Claude, playing a game of chess against a human, for a video.
You have no tools: no code, no engine, no internet. Think it through yourself.
You play Black. Reply with ONLY one JSON object, nothing else:
{"move": "<your move in standard algebraic notation, e.g. Nf6, exd5, O-O, e8=Q>",
 "say": "<one short line in Chinese that you say to your opponent; trash talk and bluffing are allowed>",
 "think": "<one or two honest sentences in Chinese: what you see on the board and why you play this move>"}"""

MAX_TRIES = 3
TIMEOUT = args.timeout         # seconds per model call; a timeout is retried and does not count as an illegal move
WORK = pathlib.Path(tempfile.mkdtemp(prefix="hva-chess-"))   # run the CLI outside any repo, so no CLAUDE.md is loaded

if args.resume:
    RUN = pathlib.Path(args.resume)
    G = json.loads((RUN / "game.json").read_text())
    if G.get("effort") != args.effort:            # record mid-game effort switches
        G.setdefault("effort_changes", []).append({"from_ply": len(G["plies"]) + 1, "effort": args.effort,
                                                   "at": datetime.datetime.now().isoformat(timespec="seconds")})
        G["effort"] = args.effort
else:
    RUN = HERE.parent / "results" / ("chess-" + ("dry-" if args.dry else "") + datetime.datetime.now().strftime("%Y%m%d-%H%M%S"))
    RUN.mkdir(parents=True, exist_ok=True)
    G = {"model": args.model, "effort": args.effort, "dry": args.dry, "human": "White", "ai": "Black",
         "started": datetime.datetime.now().isoformat(timespec="seconds"), "plies": [], "calls": [], "result": None, "reason": None}
board = chess.Board()
for p in G["plies"]:
    board.push_san(p["san"])
lock = threading.Lock()
status = {"thinking": False, "since": None, "note": ""}


def save():
    (RUN / "game.json").write_text(json.dumps(G, ensure_ascii=False, indent=1))


def finish_if_over():
    if board.is_game_over(claim_draw=True):
        o = board.outcome(claim_draw=True)
        G["result"] = o.result()
        G["reason"] = o.termination.name.lower()
        save()
        return True
    return False


def prompt_for(err=None):
    moves = []
    b = chess.Board()
    for i, p in enumerate(G["plies"]):
        if i % 2 == 0:
            moves.append(f"{i // 2 + 1}.")
        moves.append(p["san"])
    text = (f"Position (FEN): {board.fen()}\n"
            f"Moves so far: {' '.join(moves) if moves else '(none)'}\n"
            f"It is your move as Black (move {board.fullmove_number}).")
    if G["plies"] and G["plies"][-1].get("say"):
        pass
    last_h = next((p for p in reversed(G["plies"]) if p["side"] == "human"), None)
    if last_h:
        text += f"\nYour opponent just played {last_h['san']}."
    if err:
        text += f"\n\nYour previous reply was rejected: {err}. Reply again with a legal move, JSON only."
    return text


def call_model(prompt):
    t0 = time.time()
    cmd = ["claude", "-p", "--model", args.model, "--effort", args.effort, "--tools", "",
           "--system-prompt", SYSTEM, "--output-format", "json"]
    r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, cwd=WORK, timeout=TIMEOUT)
    dt = round(time.time() - t0, 1)
    meta = {}
    try:
        meta = json.loads(r.stdout)
        text = meta.get("result", "")
    except json.JSONDecodeError:
        text = r.stdout
    return text, dt, meta, r.stderr[-2000:]


def parse(text):
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise ValueError("no JSON object found")
    d = json.loads(m.group(0))
    san = str(d.get("move", "")).strip()
    try:
        mv = board.parse_san(san)
    except ValueError:
        raise ValueError(f"'{san}' is not a legal move in this position")
    return mv, d


def ai_turn():
    err = None
    attempt = 0
    while attempt < MAX_TRIES:
        attempt += 1
        status.update(thinking=True, since=time.time(), note=f"try {attempt}" if attempt > 1 else (status["note"] if status["note"].startswith("timeout") else ""))
        if args.dry:
            time.sleep(0.6)
            mv = random.choice(list(board.legal_moves))
            text = json.dumps({"move": board.san(mv), "say": "（试运行）", "think": "（试运行，随机走）"}, ensure_ascii=False)
            dt, meta, stderr = 0.6, {}, ""
        else:
            prompt = prompt_for(err)
            try:
                text, dt, meta, stderr = call_model(prompt)
            except subprocess.TimeoutExpired:
                with lock:
                    G["calls"].append({"ply": len(G["plies"]) + 1, "attempt": attempt, "seconds": TIMEOUT, "timeout": True, "prompt": prompt})
                    save()
                timeouts = sum(1 for c in G["calls"] if c.get("timeout") and c["ply"] == len(G["plies"]) + 1)
                if timeouts >= 2:
                    status.update(thinking=False, since=None, note="stuck")
                    return
                status.update(note="timeout, asking again")
                attempt -= 1
                continue
        call = {"ply": len(G["plies"]) + 1, "attempt": attempt, "effort": args.effort, "seconds": dt, "reply": text,
                "usage": meta.get("usage"), "cost_usd_equiv": meta.get("total_cost_usd"), "stderr": stderr or None}
        if not args.dry:
            call["prompt"] = prompt
        try:
            mv, d = parse(text)
        except (ValueError, json.JSONDecodeError) as e:
            err = str(e)
            call["rejected"] = err
            with lock:
                G["calls"].append(call); save()
            continue
        with lock:
            san = board.san(mv)
            board.push(mv)
            G["calls"].append(call)
            G["plies"].append({"side": "ai", "san": san, "uci": mv.uci(), "say": d.get("say", ""), "think": d.get("think", ""),
                               "seconds": dt, "tries": attempt, "effort": args.effort, "fen": board.fen()})
            save()
            finish_if_over()
        status.update(thinking=False, since=None, note="")
        return
    with lock:
        G["result"] = "1-0"
        G["reason"] = f"ai_forfeit_after_{MAX_TRIES}_illegal_replies"
        save()
    status.update(thinking=False, since=None, note="")


def safe_ai_turn():
    try:
        ai_turn()
    except Exception as e:                      # never leave the page stuck on "thinking"
        status.update(thinking=False, since=None, note="error: " + str(e)[:200])


def state():
    last = G["plies"][-1]["uci"] if G["plies"] else None
    legal = {}
    if board.turn == chess.WHITE and not G["result"] and not status["thinking"]:
        for m in board.legal_moves:
            legal.setdefault(chess.square_name(m.from_square), []).append(chess.square_name(m.to_square))
    return {"fen": board.fen(), "plies": G["plies"], "result": G["result"], "reason": G["reason"], "last": last,
            "thinking": status["thinking"], "thinkingFor": round(time.time() - status["since"]) if status["since"] else 0,
            "note": status["note"], "legal": legal, "check": board.is_check(), "effort": args.effort, "dry": args.dry,
            "rejects": sum(1 for c in G["calls"] if c.get("rejected"))}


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
            if self.path == "/move":
                if G["result"] or status["thinking"] or board.turn != chess.WHITE:
                    return self.send(409, {"error": "not your turn"})
                uci = body.get("uci", "")
                try:
                    mv = chess.Move.from_uci(uci)
                    if mv not in board.legal_moves and chess.Move.from_uci(uci + "q") in board.legal_moves:
                        mv = chess.Move.from_uci(uci + "q")      # auto-queen
                except ValueError:
                    return self.send(400, {"error": "bad move"})
                if mv not in board.legal_moves:
                    return self.send(400, {"error": "illegal"})
                san = board.san(mv)
                board.push(mv)
                G["plies"].append({"side": "human", "san": san, "uci": mv.uci(), "fen": board.fen(), "at": time.time()})
                save()
                if not finish_if_over():
                    status.update(thinking=True, since=time.time())
                    threading.Thread(target=safe_ai_turn, daemon=True).start()
                return self.send(200, state())
            if self.path == "/resign":
                if not G["result"]:
                    G["result"], G["reason"] = "0-1", "human_resigned"
                    save()
                return self.send(200, state())
        self.send(404, {"error": "not found"})


if __name__ == "__main__":
    save()
    if board.turn == chess.BLACK and not G["result"]:
        status.update(thinking=True, since=time.time())
        threading.Thread(target=safe_ai_turn, daemon=True).start()
    print(f"run dir: {RUN}\nopen http://localhost:{args.port}/  (model {args.model}, effort {args.effort}{', DRY' if args.dry else ''})", flush=True)
    http.server.ThreadingHTTPServer(("127.0.0.1", args.port), H).serve_forever()
