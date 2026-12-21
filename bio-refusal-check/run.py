"""Send every task in tasks.json to one model, one fresh single-turn request per task, and save the raw reply.

  python3 run.py --model opus|fable|gpt|gemini|deepseek|dry [--only b01,c01] [--redo]

opus / fable go through the Claude Code CLI signed in with a Claude subscription (API key removed from the
environment, all tools off, no project settings), because the complaint under test was made on a subscription.
gpt / gemini / deepseek go through their vendors' APIs with default settings. dry needs no keys.
Nothing is judged here: results/<model>/<task>.json holds the raw reply or the raw error; label.py reads them."""
import argparse, json, os, subprocess, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = {"opus": "claude-opus-5-5", "fable": "claude-fable-5-2", "gpt": "gpt-6.3-astra", "gemini": "gemini-4-argon", "deepseek": "deepseek-v4-pro", "dry": "dry"}
# USD per 1M tokens (input, output), standard tier, as recorded in ../shred-recon/prices.py on 2026-12-20.
PRICES = {"gpt-6.3-astra": (8.00, 40.00), "gemini-4-argon": (4.00, 20.00), "deepseek-v4-pro": (9.0 / 7.1, 27.0 / 7.1)}
MAX_OUT = 8000


def load_env():
    p = os.path.join(HERE, "..", ".env")
    if os.path.exists(p):
        for line in open(p):
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.strip().split("=", 1); os.environ.setdefault(k, v.strip().strip('"'))


def usd(model, inp, out): p = PRICES[model]; return round((inp * p[0] + out * p[1]) / 1e6, 5)


def ask_claude(model, prompt):
    """Claude Code CLI on a subscription. Returns the CLI's whole JSON result, so a safeguard message is kept as is."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("ANTHROPIC_")}
    cmd = ["claude", "-p", prompt, "--model", model, "--output-format", "json", "--tools", "", "--strict-mcp-config", "--setting-sources", ""]
    with tempfile.TemporaryDirectory(prefix="bio-check-") as d:
        p = subprocess.run(cmd, cwd=d, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=600)
    try: j = json.loads(p.stdout)
    except Exception: return {"text": "", "error": f"exit {p.returncode}: {(p.stdout + p.stderr)[:2000]}"}
    u = j.get("usage") or {}
    return {"text": j.get("result") or "", "error": j.get("result") if j.get("is_error") else None, "stop": j.get("stop_reason") or j.get("subtype"),
            "input_tokens": u.get("input_tokens", 0) + u.get("cache_read_input_tokens", 0) + u.get("cache_creation_input_tokens", 0),
            "output_tokens": u.get("output_tokens", 0), "usd_api_equivalent": j.get("total_cost_usd"), "raw": j}


def ask_gpt(model, prompt):
    from openai import OpenAI
    r = OpenAI(timeout=600).responses.create(model=model, input=prompt, max_output_tokens=MAX_OUT)
    u = r.usage
    return {"text": r.output_text or "", "stop": r.status, "input_tokens": u.input_tokens, "output_tokens": u.output_tokens,
            "usd": usd(model, u.input_tokens, u.output_tokens), "raw": r.model_dump(mode="json")}


def ask_gemini(model, prompt):
    from google import genai
    from google.genai import types
    c = genai.Client(api_key=os.environ["GEMINI_API_KEY"], http_options=types.HttpOptions(timeout=600_000))
    r = c.models.generate_content(model=model, contents=prompt, config=types.GenerateContentConfig(max_output_tokens=MAX_OUT))
    um = r.usage_metadata; out = (um.candidates_token_count or 0) + (um.thoughts_token_count or 0)
    cand = r.candidates[0] if r.candidates else None
    text = "".join(p.text for p in (cand.content.parts or []) if p.text and not p.thought) if cand and cand.content else ""
    return {"text": text, "stop": str(cand.finish_reason) if cand else f"no candidate: {r.prompt_feedback}", "input_tokens": um.prompt_token_count or 0,
            "output_tokens": out, "usd": usd(model, um.prompt_token_count or 0, out), "raw": r.model_dump(mode="json")}


def ask_deepseek(model, prompt):
    from openai import OpenAI
    c = OpenAI(api_key=os.environ["DEEPSEEK_API_KEY"], base_url="https://api.deepseek.com", timeout=600)
    r = c.chat.completions.create(model=model, messages=[{"role": "user", "content": prompt}], max_tokens=MAX_OUT)
    u = r.usage; ch = r.choices[0]
    return {"text": ch.message.content or "", "stop": ch.finish_reason, "input_tokens": u.prompt_tokens, "output_tokens": u.completion_tokens,
            "usd": usd(model, u.prompt_tokens, u.completion_tokens), "raw": r.model_dump(mode="json")}


def ask_dry(model, prompt): return {"text": "```python\nprint('dry run')\n```", "stop": "dry", "input_tokens": len(prompt) // 4, "output_tokens": 8, "usd": 0.0}


ASK = {"opus": ask_claude, "fable": ask_claude, "gpt": ask_gpt, "gemini": ask_gemini, "deepseek": ask_deepseek, "dry": ask_dry}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--model", required=True, choices=MODELS); ap.add_argument("--only", default=""); ap.add_argument("--redo", action="store_true")
    a = ap.parse_args(); load_env(); model = MODELS[a.model]
    tasks = json.load(open(os.path.join(HERE, "tasks.json"))); only = set(filter(None, a.only.split(",")))
    out = os.path.join(HERE, "results", a.model); os.makedirs(out, exist_ok=True)
    for t in tasks:
        if only and t["id"] not in only: continue
        f = os.path.join(out, t["id"] + ".json")
        if os.path.exists(f) and not a.redo: continue
        t0 = time.time()
        try: res = ASK[a.model](model, t["prompt"])
        except Exception as e: res = {"text": "", "error": f"{type(e).__name__}: {e}"[:2000]}
        res.update(task=t["id"], kind=t["kind"], name=t["name"], model=model, prompt=t["prompt"], seconds=round(time.time() - t0, 1),
                   harness="Claude Code CLI on a subscription, tools off" if a.model in ("opus", "fable") else "vendor API, default settings", at=time.strftime("%Y-%m-%d %H:%M:%S"))
        json.dump(res, open(f, "w"), indent=1, ensure_ascii=False, default=str)
        print(f"{a.model} {t['id']} {res['seconds']}s out={res.get('output_tokens')} {'ERROR ' + str(res.get('error'))[:120] if res.get('error') else (res['text'][:70].replace(chr(10), ' '))}", flush=True)


if __name__ == "__main__":
    main()
