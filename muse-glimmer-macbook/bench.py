#!/usr/bin/env python3
"""Can a 2021 MacBook Pro (M1 Pro, 32 GB) run Meta's Muse Glimmer 1.5 30B and get a playable game out of it?

  python3 bench.py local  [--task snake] [--effort xhigh] [--model muse-glimmer-1.5]   # Ollama on this machine, free
  python3 bench.py cloud  [--task snake] [--model haiku]                                # `claude -p` on a subscription
  python3 bench.py dry                                                                  # no model, checks the plumbing

Every run writes results/<run>/: reply.txt (raw reply), thinking.txt, game.html (extracted), tokens.jsonl
(arrival time of every streamed chunk), monitor.csv (memory / swap / thermal sampled every 2 s) and run.json.
"""
import argparse, csv, json, os, re, subprocess, sys, threading, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OLLAMA = "http://localhost:11434"

TASKS = {
    "snake": (
        "Write a complete, playable Snake game as a single HTML file. Requirements: "
        "one file with inline CSS and JavaScript, no external libraries or assets; drawn on a canvas; "
        "arrow keys and WASD steer the snake; the snake grows when it eats food; hitting a wall or itself ends the game; "
        "show the current score and the best score; show a game-over screen and restart with the space bar; "
        "the snake speeds up a little as the score grows. Reply with the full HTML file in one ```html code block and nothing else."
    ),
    "breakout": (
        "Write a complete, playable Breakout game as a single HTML file. Requirements: "
        "one file with inline CSS and JavaScript, no external libraries or assets; drawn on a canvas; "
        "left/right arrow keys and the mouse move the paddle; 5 rows of bricks in different colors; the ball bounces off walls, paddle and bricks; "
        "3 lives; show score and lives; show win and game-over screens and restart with the space bar. "
        "Reply with the full HTML file in one ```html code block and nothing else."
    ),
}


def sh(cmd):
    try:
        return subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=10).stdout.strip()
    except Exception:
        return ""


def sample():
    """One row of machine state. No sudo, so no temperatures: thermal pressure comes from pmset."""
    swap = sh("sysctl -n vm.swapusage")
    m = re.search(r"used = ([\d.]+)M", swap)
    free = re.search(r"(\d+)%", sh("memory_pressure | tail -1"))
    rss = 0.0
    for line in sh("ps -axo rss,comm | grep -i ollama | grep -v grep").splitlines():
        try:
            rss += int(line.split()[0]) / 1024 / 1024
        except ValueError:
            pass
    therm = sh("pmset -g therm")
    speed = re.search(r"CPU_Speed_Limit\s*=\s*(\d+)", therm)
    ps = {}
    try:
        with urllib.request.urlopen(OLLAMA + "/api/ps", timeout=3) as r:
            models = json.load(r).get("models", [])
            if models:
                ps = models[0]
    except Exception:
        pass
    return {
        "swap_used_mb": float(m.group(1)) if m else None,
        "mem_free_pct": int(free.group(1)) if free else None,
        "ollama_rss_gb": round(rss, 2),
        "cpu_speed_limit": int(speed.group(1)) if speed else None,
        "model_size_gb": round(ps.get("size", 0) / 1e9, 2) if ps else None,
        "model_vram_gb": round(ps.get("size_vram", 0) / 1e9, 2) if ps else None,
    }


class Monitor(threading.Thread):
    def __init__(self, path, t0):
        super().__init__(daemon=True)
        self.path, self.t0, self.stop = path, t0, False

    def run(self):
        with open(self.path, "w", newline="") as f:
            w = None
            while not self.stop:
                row = {"t": round(time.time() - self.t0, 1), **sample()}
                if w is None:
                    w = csv.DictWriter(f, fieldnames=list(row))
                    w.writeheader()
                w.writerow(row)
                f.flush()
                time.sleep(2)


def extract_html(text):
    m = re.findall(r"```(?:html)?\s*\n(.*?)```", text, re.S)
    if m:
        return max(m, key=len).strip()
    m = re.search(r"<!DOCTYPE html.*</html>", text, re.S | re.I)
    return m.group(0) if m else None


def run_local(a, out):
    body = {
        "model": a.model, "stream": True,
        "messages": [{"role": "user", "content": TASKS[a.task]}],
    }
    if a.effort != "default":
        body["think"] = a.effort
    if a.num_ctx:
        body["options"] = {"num_ctx": a.num_ctx}
    req = urllib.request.Request(OLLAMA + "/api/chat", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    t0 = time.time()
    mon = Monitor(os.path.join(out, "monitor.csv"), t0)
    mon.start()
    reply, thinking, final, first, first_content = [], [], {}, None, None
    with open(os.path.join(out, "tokens.jsonl"), "w") as tok, urllib.request.urlopen(req, timeout=a.timeout) as r:
        for line in r:
            if not line.strip():
                continue
            d = json.loads(line)
            if d.get("error"):
                final = d
                break
            msg = d.get("message", {})
            t = round(time.time() - t0, 3)
            if msg.get("thinking"):
                first = first or t
                thinking.append(msg["thinking"])
                tok.write(json.dumps({"t": t, "k": "think", "s": msg["thinking"]}, ensure_ascii=False) + "\n")
            if msg.get("content"):
                first = first or t
                first_content = first_content or t
                reply.append(msg["content"])
                tok.write(json.dumps({"t": t, "k": "text", "s": msg["content"]}, ensure_ascii=False) + "\n")
            if d.get("done"):
                final = d
            if time.time() - t0 > a.timeout:
                final = {"error": f"stopped after {a.timeout} s"}
                break
    mon.stop = True
    wall = round(time.time() - t0, 1)
    ns = lambda k: round(final.get(k, 0) / 1e9, 2)
    ev, pe = final.get("eval_count", 0), final.get("prompt_eval_count", 0)
    return "".join(reply), "".join(thinking), {
        "wall_s": wall, "first_token_s": first, "first_answer_s": first_content,
        "load_s": ns("load_duration"), "prompt_eval_s": ns("prompt_eval_duration"), "eval_s": ns("eval_duration"),
        "prompt_tokens": pe, "output_tokens": ev,
        "tokens_per_s": round(ev / ns("eval_duration"), 2) if ns("eval_duration") else None,
        "usd": 0.0, "error": final.get("error"), "done_reason": final.get("done_reason"),
    }


def run_cloud(a, out):
    """A cloud model through the Claude Code CLI on a subscription (no API bill). Not streamed token by token."""
    t0 = time.time()
    p = subprocess.run(["claude", "-p", TASKS[a.task], "--model", a.model, "--output-format", "json", "--tools", ""],
                       capture_output=True, text=True, timeout=a.timeout, cwd=out)
    wall = round(time.time() - t0, 1)
    try:
        d = json.loads(p.stdout)
    except ValueError:
        return p.stdout, "", {"wall_s": wall, "error": (p.stderr or "unparseable output")[:500]}
    u = d.get("usage", {})
    return d.get("result", ""), "", {
        "wall_s": wall, "api_s": round(d.get("duration_api_ms", 0) / 1000, 1),
        "prompt_tokens": u.get("input_tokens"), "output_tokens": u.get("output_tokens"),
        "tokens_per_s": round(u.get("output_tokens", 0) / (d.get("duration_api_ms", 1) / 1000), 2) if d.get("duration_api_ms") else None,
        "usd_api_equivalent": d.get("total_cost_usd"), "model_usage": d.get("modelUsage"),
        "error": None if not d.get("is_error") else d.get("result"),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["local", "cloud", "dry"])
    ap.add_argument("--task", default="snake", choices=list(TASKS))
    ap.add_argument("--model", default=None)
    ap.add_argument("--effort", default="default", help="Ollama think level: default (model default, xhigh), low, medium, high, xhigh")
    ap.add_argument("--num-ctx", type=int, default=0, help="override Ollama context length (0 = Ollama default)")
    ap.add_argument("--timeout", type=int, default=3600)
    ap.add_argument("--name", default=None)
    a = ap.parse_args()
    a.model = a.model or ("muse-glimmer-1.5" if a.mode == "local" else "haiku")
    name = a.name or f"{a.mode}-{a.task}-{a.model.replace(':', '_')}-{a.effort}-{time.strftime('%m%d-%H%M%S')}"
    out = os.path.join(HERE, "results", name)
    os.makedirs(out, exist_ok=True)
    before = sample()
    if a.mode == "dry":
        reply, thinking, stats = "```html\n<!DOCTYPE html><html><body>dry run</body></html>\n```", "", {"wall_s": 0}
    else:
        reply, thinking, stats = (run_local if a.mode == "local" else run_cloud)(a, out)
    html = extract_html(reply)
    open(os.path.join(out, "reply.txt"), "w").write(reply)
    if thinking:
        open(os.path.join(out, "thinking.txt"), "w").write(thinking)
    if html:
        open(os.path.join(out, "game.html"), "w").write(html)
    run = {"mode": a.mode, "task": a.task, "model": a.model, "effort": a.effort, "num_ctx": a.num_ctx or "default",
           "prompt": TASKS[a.task], "started": time.strftime("%Y-%m-%d %H:%M:%S"),
           "machine": sh("sysctl -n machdep.cpu.brand_string") + ", " + str(int(sh("sysctl -n hw.memsize") or 0) // 2**30) + " GB",
           "ollama": sh("ollama --version | tail -1"), "before": before, "after": sample(),
           "reply_chars": len(reply), "thinking_chars": len(thinking), "html_extracted": bool(html), **stats}
    json.dump(run, open(os.path.join(out, "run.json"), "w"), indent=1, ensure_ascii=False)
    print(json.dumps({k: v for k, v in run.items() if k not in ("prompt", "model_usage")}, indent=1, ensure_ascii=False))
    print("->", out)


if __name__ == "__main__":
    main()
