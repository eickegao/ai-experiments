#!/usr/bin/env python3
"""Run one model on one shredded tray, time-boxed, and score it.

  python3 run.py --model gpt|gemini|deepseek|claude|dry [--level coarse] [--minutes 30] [--budget 6] [--effort medium]

gpt / gemini / claude are the line-up: same loop, same two tools, each over its vendor's API.
claude-sub is the Claude Code CLI on a Claude subscription with its built-in tools off and the same two tools served
over MCP (mcp_tools.py); claude-code is the same CLI with its own tools (Bash, Read, Write, Edit). Both are side runs.
deepseek-v4-pro takes no image input, so it gets run_python only (kept for reference, not in the line-up).
dry needs no key: it writes blank pages through the same tool path.

The working directory lives outside the repository (the ground truth is in the repo); afterwards the log is scanned for
any reference to paths outside the working directory. Everything is copied to results/<level>/<model>/.
"""
import argparse, base64, io, json, os, shutil, subprocess, sys, tempfile, threading, time
from PIL import Image

import prices
from score import score_dir
from task import prompt

HERE = os.path.dirname(os.path.abspath(__file__))
PY = os.environ.get("SHRED_PY") or os.path.expanduser("~/.cache/shredbench/venv/bin/python")   # kept outside the repo so its path gives nothing away
MODELS = {"gpt": "gpt-6.3-astra", "grok": "grok-4.7", "gemini": "gemini-4-argon", "deepseek": "deepseek-v4-pro", "claude": "claude-fable-5-2", "claude-sub": "claude-fable-5-2", "claude-code": "claude-fable-5-2", "dry": "dry"}
Image.MAX_IMAGE_PIXELS = None
TOOLS = [
    {"name": "run_python", "description": "Run a Python script in the working directory (180 s limit per call). Returns stdout and stderr, truncated. State does not persist between calls: save what you need to files.",
     "parameters": {"type": "object", "properties": {"code": {"type": "string"}}, "required": ["code"]}},
    {"name": "view_image", "description": "Look at an image file in the working directory, or a crop of it (pixel box). It is shown to you downscaled so the longer side is at most 1568 px.",
     "parameters": {"type": "object", "properties": {"path": {"type": "string"}, "x0": {"type": "integer"}, "y0": {"type": "integer"}, "x1": {"type": "integer"}, "y1": {"type": "integer"}}, "required": ["path"]}},
]
HOW_API = "Tools: run_python (your only way to compute and to write files) and view_image (your only way to see an image). Each tool result ends with the time left."
HOW_BLIND = "Tool: run_python (your only way to compute and to write files). You cannot be shown images in this run, so inspect them through code (statistics, OCR). Each tool result ends with the time left."


class Box:
    def __init__(self, level, model, minutes, attach=None):
        if attach:                                       # the MCP tool server joins a box the runner already made
            self.dir, self.t0, self.deadline = attach
        else:
            self.dir = tempfile.mkdtemp(prefix=f"shred-{level}-{model}-")
            shutil.copy(os.path.join(HERE, "out", level, "tray.png"), self.dir)
            self.t0 = time.time(); self.deadline = self.t0 + minutes * 60
        self.n = 0
        self.log = open(os.path.join(self.dir, "_log.jsonl"), "a"); self.lock = threading.Lock()

    def left(self): return self.deadline - time.time()
    def stamp(self): s = max(0, int(self.left())); return f"\n[time left: {s // 60}:{s % 60:02d}]"

    def write(self, **rec):
        with self.lock:
            rec["t"] = round(time.time() - self.t0, 1); self.log.write(json.dumps(rec, ensure_ascii=False) + "\n"); self.log.flush()

    def call(self, name, args):
        """Returns (text, jpeg bytes or None)."""
        self.n += 1
        try:
            if name == "run_python":
                path = os.path.join(self.dir, f"_step_{self.n:03d}.py"); open(path, "w").write(args.get("code", ""))
                lim = max(5, min(180, self.left()))
                try:
                    r = subprocess.run([PY, path], cwd=self.dir, capture_output=True, text=True, timeout=lim)
                    out = (r.stdout[-5000:] + ("\n[stderr]\n" + r.stderr[-2500:] if r.stderr.strip() else "")) or "(no output)"
                except subprocess.TimeoutExpired:
                    out = f"TIMEOUT after {int(lim)} s; the script was killed."
                text, img = out, None
            elif name == "view_image":
                p = os.path.realpath(os.path.join(self.dir, args["path"]))
                if not p.startswith(os.path.realpath(self.dir) + os.sep): raise ValueError("path outside the working directory")
                im = Image.open(p).convert("RGB"); W, H = im.size
                if all(k in args for k in ("x0", "y0", "x1", "y1")): im = im.crop((args["x0"], args["y0"], args["x1"], args["y1"]))
                shown = im.size; im.thumbnail((1568, 1568)); b = io.BytesIO(); im.save(b, "JPEG", quality=88)
                text, img = f"{args['path']} is {W}x{H} px; showing a {shown[0]}x{shown[1]} px region at {im.size[0]}x{im.size[1]} px (attached).", b.getvalue()
            else:
                text, img = f"unknown tool {name}", None
        except Exception as e:
            text, img = f"ERROR {type(e).__name__}: {e}", None
        self.write(kind="tool", n=self.n, name=name, args=args, result=text, image=bool(img))
        return text + self.stamp(), img


class Usage:
    def __init__(self, model): self.model, self.inp, self.cached, self.out, self.usd, self.calls = model, 0, 0, 0, 0.0, 0
    def add(self, inp, cached, out):
        self.inp += inp; self.cached += cached; self.out += out; self.calls += 1; self.usd += prices.cost(self.model, inp, cached, out)


def run_gpt(box, task, model, effort, budget, use):
    import openai
    c = openai.OpenAI(timeout=600); tools = [{"type": "function", **t} for t in TOOLS]; inp, prev = task, None
    while box.left() > 0 and use.usd < budget:
        r = c.responses.create(model=model, input=inp, previous_response_id=prev, tools=tools, reasoning={"effort": effort}, max_output_tokens=32000)
        u = r.usage; use.add(u.input_tokens, getattr(u.input_tokens_details, "cached_tokens", 0) or 0, u.output_tokens)
        box.write(kind="model", text=r.output_text, usage=u.model_dump(), usd=round(use.usd, 4)); prev = r.id; inp = []
        for it in r.output:
            if it.type != "function_call": continue
            try: args = json.loads(it.arguments or "{}")
            except Exception: args = {}
            text, img = box.call(it.name, args); inp.append({"type": "function_call_output", "call_id": it.call_id, "output": text})
            if img: inp.append({"role": "user", "content": [{"type": "input_image", "image_url": "data:image/jpeg;base64," + base64.b64encode(img).decode()}]})
        if not inp: inp = "Time is still running." + box.stamp() + " Keep improving the files, or reply DONE if you are finished."
        if not any(i.type == "function_call" for i in r.output) and "DONE" in (r.output_text or ""): return "model said DONE"
    return "budget cap" if use.usd >= budget else "time up"


def run_gemini(box, task, model, effort, budget, use):
    from google import genai
    from google.genai import types
    c = genai.Client(api_key=os.environ["GEMINI_API_KEY"], http_options=types.HttpOptions(timeout=300_000))
    cfg = types.GenerateContentConfig(tools=[types.Tool(function_declarations=[types.FunctionDeclaration(name=t["name"], description=t["description"], parameters_json_schema=t["parameters"]) for t in TOOLS])],
                                      thinking_config=types.ThinkingConfig(thinking_level=effort), max_output_tokens=32000,
                                      automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True))
    contents = [types.Content(role="user", parts=[types.Part(text=task)])]
    while box.left() > 0 and use.usd < budget:
        try:
            r = c.models.generate_content(model=model, contents=contents, config=cfg)
        except Exception as e:
            box.write(kind="error", error=f"{type(e).__name__}: {e}"[:500]); time.sleep(5); continue
        um = r.usage_metadata; use.add(um.prompt_token_count or 0, um.cached_content_token_count or 0, (um.candidates_token_count or 0) + (um.thoughts_token_count or 0))
        cand = r.candidates[0].content if r.candidates else None; calls = [p.function_call for p in (cand.parts or []) if p.function_call] if cand else []
        text = "".join(p.text for p in (cand.parts or []) if p.text and not p.thought) if cand else ""
        box.write(kind="model", text=text, usage=um.model_dump(mode="json"), usd=round(use.usd, 4))
        if cand and cand.parts: contents.append(cand)
        parts = []
        for fc in calls:
            t, img = box.call(fc.name, dict(fc.args or {})); parts.append(types.Part.from_function_response(name=fc.name, response={"result": t}))
            if img: parts.append(types.Part.from_bytes(data=img, mime_type="image/jpeg"))
        if not calls:
            if "DONE" in text: return "model said DONE"
            parts = [types.Part(text="Time is still running." + box.stamp() + " Keep improving the files, or reply DONE if you are finished.")]
        contents.append(types.Content(role="user", parts=parts))
    return "budget cap" if use.usd >= budget else "time up"


def run_grok(box, task, model, effort, budget, use):
    """xAI, OpenAI-compatible chat completions. No effort setting is sent (the model's default reasoning). A viewed
    image goes back as a user message right after the tool results."""
    import openai
    c = openai.OpenAI(api_key=os.environ["XAI_API_KEY"], base_url="https://api.x.ai/v1", timeout=600)
    tools = [{"type": "function", "function": t} for t in TOOLS]; msgs = [{"role": "user", "content": task}]
    while box.left() > 0 and use.usd < budget:
        try:
            r = c.chat.completions.create(model=model, messages=msgs, tools=tools, max_tokens=32000)
        except openai.APIError as e:
            box.write(kind="error", error=f"{type(e).__name__}: {e}"[:500]); time.sleep(5); continue
        u = r.usage; det = getattr(u, "prompt_tokens_details", None)
        use.add(u.prompt_tokens, (getattr(det, "cached_tokens", 0) or 0) if det else 0, max(u.completion_tokens, u.total_tokens - u.prompt_tokens))
        m = r.choices[0].message; box.write(kind="model", text=m.content or "", usage=u.model_dump(), usd=round(use.usd, 4))
        a = {"role": "assistant", "content": m.content or ""}
        if m.tool_calls: a["tool_calls"] = [tc.model_dump() for tc in m.tool_calls]
        msgs.append(a); imgs = []
        for tc in m.tool_calls or []:
            try: args = json.loads(tc.function.arguments or "{}")
            except Exception: args = {}
            t, img = box.call(tc.function.name, args); msgs.append({"role": "tool", "tool_call_id": tc.id, "content": t})
            if img: imgs.append({"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + base64.b64encode(img).decode()}})
        if imgs: msgs.append({"role": "user", "content": [{"type": "text", "text": "The image(s) you asked to view:"}, *imgs]})
        if not m.tool_calls:
            if "DONE" in (m.content or ""): return "model said DONE"
            msgs.append({"role": "user", "content": "Time is still running." + box.stamp() + " Keep improving the files, or reply DONE if you are finished."})
    return "budget cap" if use.usd >= budget else "time up"


def run_deepseek(box, task, model, effort, budget, use):
    import openai
    c = openai.OpenAI(api_key=os.environ["DEEPSEEK_API_KEY"], base_url="https://api.deepseek.com", timeout=600)
    tools = [{"type": "function", "function": TOOLS[0]}]; msgs = [{"role": "user", "content": task}]
    while box.left() > 0 and use.usd < budget:
        r = c.chat.completions.create(model=model, messages=msgs, tools=tools, max_tokens=32000, extra_body={"thinking": {"type": "enabled"}, "reasoning_effort": effort})
        u = r.usage; use.add(u.prompt_tokens, getattr(u, "prompt_cache_hit_tokens", 0) or 0, u.completion_tokens)
        m = r.choices[0].message; box.write(kind="model", text=m.content or "", usage=u.model_dump(), usd=round(use.usd, 4))
        a = {"role": "assistant", "content": m.content or ""}
        if getattr(m, "reasoning_content", None): a["reasoning_content"] = m.reasoning_content
        if m.tool_calls: a["tool_calls"] = [tc.model_dump() for tc in m.tool_calls]
        msgs.append(a)
        for tc in m.tool_calls or []:
            try: args = json.loads(tc.function.arguments or "{}")
            except Exception: args = {}
            t, _ = box.call(tc.function.name, args); msgs.append({"role": "tool", "tool_call_id": tc.id, "content": t})
        if not m.tool_calls:
            if "DONE" in (m.content or ""): return "model said DONE"
            msgs.append({"role": "user", "content": "Time is still running." + box.stamp() + " Keep improving the files, or reply DONE if you are finished."})
    return "budget cap" if use.usd >= budget else "time up"


def run_claude(box, task, model, effort, budget, use):
    """Anthropic Messages API, same loop and tools as the others; view_image results come back as an image block
    inside the tool result. The conversation prefix is cached (top-level cache_control)."""
    import anthropic
    c = anthropic.Anthropic(timeout=900); tools = [{"name": t["name"], "description": t["description"], "input_schema": t["parameters"]} for t in TOOLS]
    msgs = [{"role": "user", "content": task}]
    while box.left() > 0 and use.usd < budget:
        with c.messages.stream(model=model, max_tokens=32000, tools=tools, messages=msgs, output_config={"effort": effort}, cache_control={"type": "ephemeral"}) as st:
            r = st.get_final_message()
        u = r.usage; cr, cw = u.cache_read_input_tokens or 0, u.cache_creation_input_tokens or 0
        use.inp += u.input_tokens + cr + cw; use.cached += cr; use.out += u.output_tokens; use.calls += 1
        use.usd += (u.input_tokens * 8.00 + cw * 8.00 * 1.25 + cr * 0.20 + u.output_tokens * 40.00) / 1e6
        text = "".join(b.text for b in r.content if b.type == "text"); box.write(kind="model", text=text, usage=u.model_dump(mode="json"), stop=r.stop_reason, usd=round(use.usd, 4))
        msgs.append({"role": "assistant", "content": r.content}); out = []
        for b in r.content:
            if b.type != "tool_use": continue
            t, img = box.call(b.name, dict(b.input or {})); content = [{"type": "text", "text": t}]
            if img: content.append({"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": base64.b64encode(img).decode()}})
            out.append({"type": "tool_result", "tool_use_id": b.id, "content": content})
        if not out:
            if r.stop_reason == "refusal": return "refusal"
            if "DONE" in text: return "model said DONE"
            out = [{"type": "text", "text": "Time is still running." + box.stamp() + " Keep improving the files, or reply DONE if you are finished."}]
        msgs.append({"role": "user", "content": out})
    return "budget cap" if use.usd >= budget else "time up"


def run_claude_sub(box, task, model, effort, budget, use, native=False):
    """Claude Code CLI, signed in with a Claude subscription (API key removed from the environment).
    Default: Claude Code's own tools are switched off and it gets the same two tools as the API models (run_python,
    view_image), served by mcp_tools.py from the same Box code. native=True (--model claude-code): Bash, Read, Write, Edit."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("ANTHROPIC_")}; env["MCP_TOOL_TIMEOUT"] = "240000"
    cmd = ["claude", "-p", task, "--model", model, "--output-format", "stream-json", "--verbose", "--strict-mcp-config", "--setting-sources", ""]
    if native:
        cmd += ["--tools", "Bash,Read,Write,Edit", "--allowedTools", "Bash", "Read", "Write", "Edit"]
    else:
        cfg = {"mcpServers": {"bench": {"command": PY, "args": [os.path.join(HERE, "mcp_tools.py")],
                                        "env": {"SHRED_BOX": json.dumps([box.dir, box.t0, box.deadline])}}}}
        cmd += ["--tools", "", "--mcp-config", json.dumps(cfg), "--allowedTools", "mcp__bench__run_python", "mcp__bench__view_image"]
    p = subprocess.Popen(cmd, cwd=box.dir, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    killer = threading.Timer(max(1, box.left()), p.kill); killer.start(); seen, end = set(), "time up (killed)"; calls = 0
    for line in p.stdout:
        try: ev = json.loads(line)
        except Exception: box.write(kind="raw", line=line[:500]); continue
        box.write(kind="claude", event=ev)
        if ev.get("type") == "assistant":
            m = ev.get("message", {}); u = m.get("usage") or {}
            if m.get("id") not in seen and u:
                seen.add(m.get("id")); cr, cw = u.get("cache_read_input_tokens", 0), u.get("cache_creation_input_tokens", 0)
                use.inp += u.get("input_tokens", 0) + cr + cw; use.cached += cr; use.out += u.get("output_tokens", 0); use.calls += 1
            calls += sum(1 for b in m.get("content", []) if b.get("type") == "tool_use")
        if ev.get("type") == "result":
            use.usd = ev.get("total_cost_usd") or 0.0; end = "model finished" if not ev.get("is_error") else f"error: {str(ev.get('result'))[:200]}"
    p.wait(); killer.cancel(); box.n = calls; return end


def run_claude_code(box, task, model, effort, budget, use):
    return run_claude_sub(box, task, model, effort, budget, use, native=True)


def run_dry(box, task, model, effort, budget, use):
    box.call("run_python", {"code": "from PIL import Image\nimport json\n[Image.new('RGB',(1728,2232),'white').save(f'page{i}.png') for i in range(1,5)]\njson.dump({},open('answers.json','w'))\nprint('blank pages written')"})
    box.call("view_image", {"path": "tray.png", "x0": 0, "y0": 0, "x1": 2000, "y1": 2000}); return "dry run"


def watcher(box, level, stop, track):
    """Every 2 minutes: score what is on disk and keep a small picture of the four pages (for the video)."""
    while not stop.wait(120):
        try:
            tmp = tempfile.mkdtemp(prefix="shred-snap-")
            for f in ["page1.png", "page2.png", "page3.png", "page4.png", "answers.json"]:
                if os.path.exists(os.path.join(box.dir, f)): shutil.copy(os.path.join(box.dir, f), tmp)
            s = score_dir(tmp, level); t = int(time.time() - box.t0)
            track.append({"t": t, "content_pct": s["content_pct"], "answers_correct": s["answers_correct"]}); sheet(tmp, os.path.join(box.dir, f"_snap_{t:04d}.jpg")); shutil.rmtree(tmp)
        except Exception as e:
            track.append({"t": int(time.time() - box.t0), "error": f"{type(e).__name__}: {e}"})


def sheet(d, out):
    im = Image.new("RGB", (4 * 432, 558), "#888")
    for i in range(4):
        try: im.paste(Image.open(os.path.join(d, f"page{i + 1}.png")).convert("RGB").resize((432, 558)), (432 * i, 0))
        except Exception: pass
    im.save(out, quality=85)


def slim(o):
    """Drop inline image data (base64) from a log record; the pictures themselves are files in the same directory."""
    if isinstance(o, dict): return {k: slim(v) for k, v in o.items()}
    if isinstance(o, list): return [slim(v) for v in o]
    return f"<{len(o)} chars omitted>" if isinstance(o, str) and len(o) > 20000 else o


def copy_out(src_dir, out):
    for f in os.listdir(src_dir):
        p = os.path.join(src_dir, f)
        if f == "_log.jsonl":
            with open(os.path.join(out, f), "w") as w:
                for line in open(p): w.write(json.dumps(slim(json.loads(line)), ensure_ascii=False) + "\n")
        elif f != "tray.png" and os.path.isfile(p) and os.path.getsize(p) < 30e6: shutil.copy(p, out)


def audit(box):
    """Words in tool calls that point outside the working directory or at the network (to be read by a human)."""
    bad = set()
    for line in open(os.path.join(box.dir, "_log.jsonl")):
        if '"kind": "tool"' not in line and '"tool_use"' not in line: continue
        low = line.lower()
        bad.update(w for w in ("truth.json", "docs_src", "aiexperiments", "http://", "https://", "urllib", "requests.", "socket") if w in low)
    return sorted(bad)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--model", required=True, choices=MODELS); ap.add_argument("--level", default="coarse")
    ap.add_argument("--minutes", type=float, default=30); ap.add_argument("--budget", type=float, default=6.0); ap.add_argument("--effort", default="medium")
    ap.add_argument("--tag", default=""); a = ap.parse_args()
    for line in open(os.path.join(HERE, "..", ".env")):
        if "=" in line and not line.startswith("#"): k, v = line.strip().split("=", 1); os.environ.setdefault(k, v.strip('"'))
    model = MODELS[a.model]; truth = json.load(open(os.path.join(HERE, "out", a.level, "truth.json")))
    box = Box(a.level, a.model, a.minutes); use = Usage(model)
    cc = a.model in ("claude-sub", "claude-code")
    how = HOW_BLIND if a.model == "deepseek" else HOW_API
    if a.model == "claude-code":
        how = "Tools: Bash, Read (also shows you images), Write, Edit. Check the clock with `date`; you started at " + time.strftime("%H:%M:%S") + f" and must be done by {time.strftime('%H:%M:%S', time.localtime(box.deadline))} local time, when the session is cut off."
    task = prompt(a.level, truth["strip_mm"], int(a.minutes), PY, how); box.write(kind="task", model=model, effort=a.effort, prompt=task)
    stop, track = threading.Event(), []; threading.Thread(target=watcher, args=(box, a.level, stop, track), daemon=True).start()
    try:
        end = globals()["run_" + a.model.replace("-", "_")](box, task, model, a.effort, a.budget, use)
    except Exception as e:
        end = f"crashed: {type(e).__name__}: {e}"[:600]
    stop.set(); secs = round(time.time() - box.t0, 1); res = score_dir(box.dir, a.level); sheet(box.dir, os.path.join(box.dir, "_final.jpg"))
    res.update(model=model, level=a.level, minutes_allowed=a.minutes, seconds_used=secs, ended=end, tool_calls=box.n, model_calls=use.calls,
               tokens={"input": use.inp, "cached": use.cached, "output": use.out}, usd=round(use.usd, 4),
               usd_note="API-equivalent estimate from the CLI, not billed (subscription)" if cc else "API cost at list price",
               effort="Claude Code default" if cc else ("model default (none sent)" if a.model == "grok" else a.effort),
               harness={"claude-sub": "Claude Code CLI on a subscription, built-in tools off, same run_python / view_image over MCP", "claude-code": "Claude Code CLI on a subscription (Bash, Read, Write, Edit)"}.get(a.model, "tool loop in run.py"),
               progress=track, outside_references=audit(box))
    out = os.path.join(HERE, "results", a.level, a.model + (("-" + a.tag) if a.tag else "")); shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
    json.dump(res, open(os.path.join(out, "result.json"), "w"), indent=1, ensure_ascii=False); box.log.close()
    copy_out(box.dir, out)
    print(f"{model} [{a.level}] {end}: pieces {res['content_placed']}/{res['content_pieces']} = {res['content_pct']}%, answers {res['answers_correct']}/{res['answers_total']}, "
          f"{secs:.0f} s, {box.n} tool calls, ${use.usd:.2f} -> {out}")


if __name__ == "__main__":
    main()
