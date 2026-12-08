"""Human vs Claude Fable: which number is bigger, played in a local web page.

Both sides get the same 10 questions (compare/questions.json). The human answers in the
page; Claude Fable answers the same questions one by one through the Claude Code CLI
(`claude -p`, subscription, no tools). Neither side sees the other's answers until both
are done. Answers are graded exactly with fractions; ties on score go to total time.
Everything is written to results/<run>/compare.json.

Usage: .venv/bin/python compare/server.py [--effort high] [--port 8791] [--dry]
Then open http://localhost:8791/ and press Start (the AI starts at the same moment).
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
from fractions import Fraction

HERE = pathlib.Path(__file__).resolve().parent
ap = argparse.ArgumentParser()
ap.add_argument("--effort", default="high", choices=["low", "medium", "high", "xhigh", "max"])
ap.add_argument("--model", default="claude-fable-5-2")
ap.add_argument("--port", type=int, default=8791)
ap.add_argument("--timeout", type=int, default=1800)
ap.add_argument("--dry", action="store_true")
args = ap.parse_args()

QS = json.loads((HERE / "questions.json").read_text())
SYSTEM = """You are Claude, in a number-comparison contest against a human, for a video.
You have no tools: no code, no calculator, no internet. Work it out yourself.
Write ALL the given numbers exactly as given (same spelling), ordered from largest to smallest,
separated by " > " or " = " (use "=" when two numbers are exactly equal). Example: "2 > 1.5 = 1.50 > -3".
Reply with ONLY one JSON object, nothing else:
{"answer": "<the ordered numbers>",
 "say": "<one short line in Chinese to your opponent; trash talk is allowed>",
 "think": "<one or two honest sentences in Chinese: how you decided>"}"""
MAX_TRIES = 3
WORK = pathlib.Path(tempfile.mkdtemp(prefix="hva-compare-"))

RUN = HERE.parent / "results" / ("compare-" + ("dry-" if args.dry else "") + datetime.datetime.now().strftime("%Y%m%d-%H%M%S"))
RUN.mkdir(parents=True, exist_ok=True)
R = {"model": args.model, "effort": args.effort, "dry": args.dry, "questions": QS,
     "started": None, "human": [], "ai": [], "calls": []}
lock = threading.Lock()
human_shown = {}


def save():
    (RUN / "compare.json").write_text(json.dumps(R, ensure_ascii=False, indent=1))


def truth(nums):
    """Correct answer as a list of groups (sets of spellings), largest first."""
    s = sorted(nums, key=lambda x: -Fraction(x))
    groups = [[s[0]]]
    for a, b in zip(s, s[1:]):
        if Fraction(a) == Fraction(b):
            groups[-1].append(b)
        else:
            groups.append([b])
    return [sorted(g) for g in groups]


def parse_answer(text, nums):
    """'a > b = c' -> groups; raises ValueError if the numbers don't match the question."""
    t = text.replace("−", "-").replace("＞", ">").replace("＝", "=").strip()
    tokens = re.split(r"\s*([>=])\s*", t)
    vals, ops = tokens[0::2], tokens[1::2]
    if sorted(vals) != sorted(nums):
        raise ValueError(f"the answer must list exactly these numbers, each once, as written: {', '.join(nums)}")
    groups = [[vals[0]]]
    for op, v in zip(ops, vals[1:]):
        if op == "=":
            groups[-1].append(v)
        else:
            groups.append([v])
    return [sorted(g) for g in groups]


def grade(groups, nums):
    return groups == truth(nums)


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
        base = f"Question {q['id']} of {len(QS)}.\nNumbers: {', '.join(q['numbers'])}\nTask: {q['question']}"
        err, total = None, 0.0
        for attempt in range(1, MAX_TRIES + 1):
            prompt = base + (f"\n\nYour previous reply was rejected: {err}. Reply again, JSON only." if err else "")
            if args.dry:
                time.sleep(0.5)
                nums = q["numbers"][:]; random.shuffle(nums)
                text, dt, meta = json.dumps({"answer": " > ".join(nums), "say": "（试运行）", "think": "（随机）"}, ensure_ascii=False), 0.5, {}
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
                groups = parse_answer(str(d.get("answer", "")), q["numbers"])
            except (ValueError, json.JSONDecodeError) as e:
                err = str(e); call["rejected"] = err
                with lock:
                    R["calls"].append(call); save()
                continue
            with lock:
                R["calls"].append(call)
                R["ai"].append({"q": q["id"], "answer": d.get("answer"), "groups": groups, "correct": grade(groups, q["numbers"]),
                                "seconds": round(total, 1), "tries": attempt, "say": d.get("say", ""), "think": d.get("think", "")})
                save()
            break
        else:
            with lock:
                R["ai"].append({"q": q["id"], "answer": None, "groups": None, "correct": False, "seconds": round(total, 1),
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
        s["question"] = {"id": q["id"], "numbers": q["numbers"], "question": q["question"]}
    if done:                                     # reveal everything only when both sides are finished
        s["truth"] = [" ".join(" = ".join(g) if i == 0 else "> " + " = ".join(g) for i, g in enumerate(truth(q["numbers"]))) for q in QS]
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
                try:
                    groups = parse_answer(body.get("answer", ""), q["numbers"])
                except ValueError as e:
                    return self.send(400, {"error": str(e)})
                t0 = human_shown.get(q["id"], time.time())
                R["human"].append({"q": q["id"], "answer": body["answer"], "groups": groups, "correct": grade(groups, q["numbers"]),
                                   "seconds": round(time.time() - t0, 1)})
                save()
                return self.send(200, state())
        self.send(404, {"error": "not found"})


if __name__ == "__main__":
    save()
    print(f"run dir: {RUN}\nopen http://localhost:{args.port}/  (model {args.model}, effort {args.effort}{', DRY' if args.dry else ''})", flush=True)
    http.server.ThreadingHTTPServer(("127.0.0.1", args.port), H).serve_forever()
