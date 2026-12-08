"""Human vs Claude Fable: write a Chinese sentence with an exact number of characters.

Both sides get the same 5 prompts (sentence/questions.json): a topic and a character count.
Only Chinese characters (Han) count; punctuation does not; digits and Latin letters are not
allowed. The program counts, and one character off is a miss. The human has 60 seconds per
prompt and sees a live counter of Chinese characters. Claude Fable answers through `claude -p` (subscription, no tools).
Ties on score go to total time. Everything is written to results/<run>/sentence.json.

Usage: .venv/bin/python sentence/server.py [--effort high] [--port 8793] [--dry]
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
ap.add_argument("--port", type=int, default=8793)
ap.add_argument("--timeout", type=int, default=1800)
ap.add_argument("--dry", action="store_true")
args = ap.parse_args()

QS = json.loads((HERE / "questions.json").read_text())
SYSTEM = """You are Claude, in a contest against a human, for a video: write one Chinese sentence
(or a few, for long ones) on the given topic with EXACTLY the given number of Chinese characters.
Only Chinese characters count; punctuation does not count. Do not use digits or Latin letters.
You have no tools: no code, no counter, no internet. Count it yourself.
Reply with ONLY one JSON object, nothing else:
{"answer": "<your sentence>",
 "say": "<one short line in Chinese to your opponent; trash talk is allowed>",
 "think": "<one or two honest sentences in Chinese: how you made sure of the count>"}"""
MAX_TRIES = 3
WORK = pathlib.Path(tempfile.mkdtemp(prefix="hva-sentence-"))

RUN = HERE.parent / "results" / ("sentence-" + ("dry-" if args.dry else "") + datetime.datetime.now().strftime("%Y%m%d-%H%M%S"))
RUN.mkdir(parents=True, exist_ok=True)
R = {"model": args.model, "effort": args.effort, "dry": args.dry, "questions": QS,
     "started": None, "human": [], "ai": [], "calls": []}
lock = threading.Lock()
human_shown = {}


def save():
    (RUN / "sentence.json").write_text(json.dumps(R, ensure_ascii=False, indent=1))


HAN = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")
LIMIT = 60          # seconds the human gets per prompt (plus a little slack for the network)


def han_count(text):
    return len(HAN.findall(text))


def parse_answer(text, q):
    t = text.strip()
    if not han_count(t):
        raise ValueError("the answer must be a Chinese sentence")
    if re.search(r"[0-9A-Za-z０-９Ａ-Ｚａ-ｚ]", t):
        raise ValueError("digits and Latin letters are not allowed; write numbers in Chinese characters")
    return han_count(t)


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


def ai_run():
    for q in QS:
        base = f"Prompt {q['id']} of {len(QS)}.\nTopic: {q['topic']}\nExactly {q['chars']} Chinese characters (punctuation not counted)."
        err, total = None, 0.0
        for attempt in range(1, MAX_TRIES + 1):
            prompt = base + (f"\n\nYour previous reply was rejected: {err}. Reply again, JSON only." if err else "")
            if args.dry:
                time.sleep(0.5)
                text, dt, meta = json.dumps({"answer": "测" * (q["chars"] + random.choice([-1, 0, 0, 1])) + "。", "say": "（试运行）", "think": "（随机）"}, ensure_ascii=False), 0.5, {}
            else:
                try:
                    text, dt, meta = call_model(prompt)
                except subprocess.TimeoutExpired:
                    text, dt, meta = "", float(args.timeout), {"timeout": True}
            total += dt
            call = {"q": q["id"], "attempt": attempt, "effort": args.effort, "seconds": dt, "prompt": prompt, "reply": text,
                    "usage": meta.get("usage"), "cost_usd_equiv": meta.get("total_cost_usd")}
            try:
                m = re.search(r"\{.*\}", text, re.S)
                if not m:
                    raise ValueError("no JSON object found")
                d = json.loads(m.group(0))
                count = parse_answer(str(d.get("answer", "")), q)
            except (ValueError, json.JSONDecodeError) as e:
                err = str(e); call["rejected"] = err
                with lock:
                    R["calls"].append(call); save()
                continue
            with lock:
                R["calls"].append(call)
                R["ai"].append({"q": q["id"], "answer": d.get("answer"), "count": count, "correct": count == q["chars"],
                                "seconds": round(total, 1), "tries": attempt, "say": d.get("say", ""), "think": d.get("think", "")})
                save()
            break
        else:
            with lock:
                R["ai"].append({"q": q["id"], "answer": None, "count": None, "correct": False, "seconds": round(total, 1),
                                "tries": MAX_TRIES, "say": "", "think": "", "forfeit": True})
                save()


def safe_ai_run():
    try:
        ai_run()
    except Exception as e:
        with lock:
            R["ai_error"] = str(e)[:300]; save()


def summary(side):
    rows = R[side]
    return {"answered": len(rows), "score": sum(1 for r in rows if r["correct"]),
            "seconds": round(sum(r["seconds"] for r in rows), 1)}


def state():
    done = len(R["human"]) == len(QS) and len(R["ai"]) == len(QS)
    s = {"n": len(QS), "started": R["started"] is not None, "humanIndex": len(R["human"]),
         "aiAnswered": len(R["ai"]), "done": done, "effort": args.effort, "dry": args.dry, "aiError": R.get("ai_error")}
    if len(R["human"]) < len(QS) and R["started"]:
        q = QS[len(R["human"])]
        s["question"] = {"id": q["id"], "topic": q["topic"], "chars": q["chars"], "limit": LIMIT}
    if done:                                     # reveal everything only when both sides are finished
        s["questions"] = QS
        s["human"], s["ai"] = R["human"], R["ai"]
        s["humanSum"], s["aiSum"] = summary("human"), summary("ai")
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
                s = state()
                if "question" in s:
                    human_shown.setdefault(s["question"]["id"], time.time())   # the clock starts when the question is first shown
                return self.send(200, s)
        self.send(404, {"error": "not found"})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        with lock:
            if self.path == "/start":
                if R["started"] is None:
                    R["started"] = datetime.datetime.now().isoformat(timespec="seconds"); save()
                    threading.Thread(target=safe_ai_run, daemon=True).start()
                return self.send(200, state())
            if self.path == "/answer":
                i = len(R["human"])
                if not R["started"] or i >= len(QS):
                    return self.send(409, {"error": "not now"})
                q = QS[i]
                text = body.get("answer", "")
                t0 = human_shown.get(q["id"], time.time())
                dt = round(time.time() - t0, 1)
                late = dt > LIMIT + 3
                bad = None
                try:
                    count = parse_answer(text, q)
                except ValueError as e:
                    if not body.get("timeup"):
                        return self.send(400, {"error": "只能写汉字和标点，不能有数字或字母" if "Latin" in str(e) else "请写一句中文"})
                    count, bad = han_count(text), str(e)
                R["human"].append({"q": q["id"], "answer": text, "count": count, "correct": count == q["chars"] and not late and not bad,
                                   "seconds": min(dt, LIMIT), "timeup": bool(body.get("timeup")), "late": late, "invalid": bad})
                save()
                return self.send(200, state())
        self.send(404, {"error": "not found"})


if __name__ == "__main__":
    save()
    print(f"run dir: {RUN}\nopen http://localhost:{args.port}/  (model {args.model}, effort {args.effort}{', DRY' if args.dry else ''})", flush=True)
    http.server.ThreadingHTTPServer(("127.0.0.1", args.port), H).serve_forever()
