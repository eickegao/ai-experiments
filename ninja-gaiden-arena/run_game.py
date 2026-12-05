#!/usr/bin/env python3
"""Let an LLM play Ninja Gaiden II (Famicom) Stage 1 through a pause-and-ask harness.

Every decision: the emulator is paused, the model gets the current frame (2x PNG) plus a short
state line (health, lives, score, timer, last actions) and answers with JSON
{"buttons": [...], "frames": N, "why": "..."}; we hold those buttons for N frames and ask again.
Every emulated frame is written to an mp4 at 60 fps, so the replay looks like real-time play.

  python run_game.py --agent dry --max-calls 50          # free: scripted agent, no API key
  python run_game.py --agent grok --max-calls 20         # paid: xAI Grok (XAI_API_KEY in repo-root .env)
  python run_game.py --agent grok --list-models          # show xAI model ids available to the key
"""
import argparse, base64, gzip, io, json, os, random, re, subprocess, sys, time, urllib.request, warnings, wave
warnings.filterwarnings("ignore")
import numpy as np, stable_retro as retro
from PIL import Image

H = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(H)
retro.data.Integrations.add_custom_path(os.path.join(H, "integration"))
GAME = "NinjaGaiden2CN-Nes"
STATE = os.path.join(H, "integration", GAME, "Stage1.state")
BUTTONS_OK = ["LEFT", "RIGHT", "UP", "DOWN", "A", "B"]          # A = jump, B = sword; UP+B = ninja art

# Price table (USD per 1M tokens). Fill from `--list-models` / xAI console before a paid run; cost is recorded per call.
PRICES = {"grok-4.7": {"in": 2.0, "out": 6.0}, "grok-4.6": {"in": 2.0, "out": 6.0}, "grok-4.3": {"in": 1.25, "out": 2.5},
          "claude-opus-5-5": {"in": 4.0, "out": 20.0}, "claude-sonnet-5-5": {"in": 2.0, "out": 10.0}, "claude-fable-5-2": {"in": 8.0, "out": 40.0},
          "gpt-6.2-astra": {"in": 8.0, "out": 40.0}, "gemini-4-argon": {"in": 4.0, "out": 20.0}, "gemini-4-carbon": {"in": 4.0, "out": 20.0}, "gemini-4-neon": {"in": 4.0, "out": 20.0}}   # watersort-fog-arena/arena/prices.py; Gemini doubled on 2026-12-01   # from GET /v1/language-models, 2026-12-04

SYSTEM = """You are playing Ninja Gaiden II (NES) as Ryu Hayabusa. Goal: clear Stage 1 (acts 1-1, 1-2, then the boss) without losing all lives.
Controls: RIGHT/LEFT walk, A jump, B sword slash, UP+B use the ninja art (special weapon, costs ninpo).
Ryu sticks to any wall or pillar he jumps into and can climb it with UP/DOWN, but he can NOT climb over the top edge onto the top. Jumping toward the wall he is clinging to does nothing. To get onto a pillar top or past a wall: press A together with the direction AWAY from the wall (e.g. LEFT+A when the wall is on his right) to kick off, then in the next turn hold the direction toward the wall/goal (RIGHT) while still in the air to land on top or fly past it.
Each turn you see one screenshot. The game is paused while you think. You choose which buttons to hold and for how many frames (1-30; 60 frames = 1 second).
Reply with ONLY a JSON object: {"buttons": ["RIGHT", "A"], "frames": 12, "why": "short reason"}. Use an empty list to stand still."""


def load_env():
    p = os.path.join(ROOT, ".env")
    if os.path.exists(p):
        for line in open(p):
            m = re.match(r"\s*([A-Z_][A-Z0-9_]*)\s*=\s*(.*)\s*$", line)
            if m and m.group(1) not in os.environ: os.environ[m.group(1)] = m.group(2).strip().strip('"').strip("'")


def png_b64(obs, scale=2):
    im = Image.fromarray(obs).resize((obs.shape[1] * scale, obs.shape[0] * scale), Image.NEAREST)
    buf = io.BytesIO(); im.save(buf, "PNG"); return base64.b64encode(buf.getvalue()).decode()


def xai(path, body=None):
    req = urllib.request.Request("https://api.x.ai/v1" + path, data=json.dumps(body).encode() if body else None,
                                 headers={"Authorization": "Bearer " + os.environ["XAI_API_KEY"], "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r: return json.loads(r.read())


class GrokAgent:
    def __init__(self, model): self.model, self.history = model, []
    def act(self, obs, status, demo=None):
        content = [{"type": "image_url", "image_url": {"url": "data:image/png;base64," + png_b64(obs), "detail": "high"}},
                   {"type": "text", "text": status}]
        if demo:   # (screenshot from the human run at the most similar spot, what the human pressed next)
            content += [{"type": "text", "text": "HUMAN DEMO — the closest moment from a human playthrough of this stage (second image). " + demo[1]},
                        {"type": "image_url", "image_url": {"url": "data:image/png;base64," + png_b64(demo[0]), "detail": "high"}}]
        t0 = time.time()
        r = xai("/chat/completions", {"model": self.model, "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": content}], "temperature": 0.3})
        txt = r["choices"][0]["message"]["content"] or ""
        u = r.get("usage", {})
        return txt, {"in": u.get("prompt_tokens", 0), "out": u.get("completion_tokens", 0) + (u.get("completion_tokens_details") or {}).get("reasoning_tokens", 0), "sec": round(time.time() - t0, 2), "usage": u}


class ClaudeAgent:
    """Same prompt, same screenshot, same demo hint as GrokAgent; sent through the Anthropic SDK."""
    def __init__(self, model):
        import anthropic
        self.model, self.client = model, anthropic.Anthropic(max_retries=0)   # retries are handled by the game loop (game stays paused)
    def act(self, obs, status, demo=None):
        img = lambda o: {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": png_b64(o)}}
        content = [img(obs), {"type": "text", "text": status}]
        if demo:
            content += [{"type": "text", "text": "HUMAN DEMO — the closest moment from a human playthrough of this stage (next image). " + demo[1]}, img(demo[0])]
        t0 = time.time()
        r = self.client.beta.messages.create(model=self.model, max_tokens=16000, system=SYSTEM, messages=[{"role": "user", "content": content}],
                                             output_config={"effort": "high" if "fable" in self.model else "medium"}, betas=["server-side-fallback-2026-07-01"], fallbacks="default")
        if r.stop_reason == "refusal": raise RuntimeError(f"refusal: {r.stop_details}")
        txt = "".join(b.text for b in r.content if b.type == "text")
        return txt, {"in": r.usage.input_tokens, "out": r.usage.output_tokens, "sec": round(time.time() - t0, 2), "usage": {"in": r.usage.input_tokens, "out": r.usage.output_tokens}}


class CompatAgent:
    """OpenAI-style chat completions (OpenAI itself, Gemini's OpenAI-compatible endpoint). Same prompt and hints as Grok."""
    BASE = {"openai": ("https://api.openai.com/v1", "OPENAI_API_KEY"),
            "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai", "GEMINI_API_KEY")}
    def __init__(self, provider, model): self.provider, self.model = provider, model
    def act(self, obs, status, demo=None):
        url = lambda o: {"type": "image_url", "image_url": {"url": "data:image/png;base64," + png_b64(o), "detail": "high"}}
        content = [url(obs), {"type": "text", "text": status}]
        if demo: content += [{"type": "text", "text": "HUMAN DEMO — the closest moment from a human playthrough of this stage (next image). " + demo[1]}, url(demo[0])]
        base, key = self.BASE[self.provider]
        body = {"model": self.model, "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": content}], "reasoning_effort": "medium"}
        t0 = time.time()
        req = urllib.request.Request(base + "/chat/completions", data=json.dumps(body).encode(),
                                     headers={"Authorization": "Bearer " + os.environ[key], "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=180) as resp: r = json.loads(resp.read())
        txt = r["choices"][0]["message"]["content"] or ""
        u = r.get("usage", {})
        # bill everything that isn't the prompt as output (covers providers that report thinking outside completion_tokens)
        out = max(u.get("completion_tokens", 0), u.get("total_tokens", 0) - u.get("prompt_tokens", 0))
        return txt, {"in": u.get("prompt_tokens", 0), "out": out, "sec": round(time.time() - t0, 2), "usage": u}


class DryAgent:
    """Free scripted baseline: walk right, jump now and then, slash now and then."""
    def act(self, obs, status, demo=None):
        b = ["RIGHT"] + (["A"] if random.random() < 0.35 else []) + (["B"] if random.random() < 0.3 else [])
        return json.dumps({"buttons": b, "frames": random.choice([6, 10, 15]), "why": "dry-run script"}), {"in": 0, "out": 0, "sec": 0.0}


def parse(txt):
    m = re.search(r"\{.*\}", txt, re.S)
    try: d = json.loads(m.group(0)) if m else {}
    except Exception: d = {}
    btn = [b.upper() for b in d.get("buttons", []) if isinstance(b, str) and b.upper() in BUTTONS_OK]
    try: n = int(d.get("frames", 10))
    except Exception: n = 10
    return btn, max(1, min(30, n)), str(d.get("why", ""))[:200], bool(m)


def build_demo(path, feat):
    """Replay a human run once (before the main emulator exists: one emulator per process) and keep a snapshot every 6 frames."""
    inputs = json.load(open(path))["inputs"]
    denv = retro.make(GAME, state=STATE, inttype=retro.data.Integrations.ALL, use_restricted_actions=retro.Actions.ALL)
    dobs, _ = denv.reset(); DB = {b: i for i, b in enumerate(denv.buttons)}
    frames, feats = [], []
    for i, k in enumerate(inputs):
        da = np.zeros(len(denv.buttons), dtype=np.int8)
        for b in filter(None, k.split("+")): da[DB[b]] = 1
        dobs, *_ = denv.step(da)
        if i % 6 == 0: frames.append((i, dobs.copy())); feats.append(feat(dobs))
    denv.close()
    print(f"demo: {len(inputs)} human frames, {len(frames)} snapshots", flush=True)
    return frames, feats, inputs

def build_demo_video(path, feat, fps=10):
    """A screen recording of a human playthrough (any emulator), trimmed to gameplay. Frames are scaled to the NES's
    256x240 and cropped by 8 px top/left to line up with stable-retro's 240x224 picture. No button data: the hint is
    "where the human went next" (now / +1 s / +2 s), not which buttons they pressed."""
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", path, "-vf", f"fps={fps},scale=256:240:flags=area", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    v = np.frombuffer(raw, np.uint8).reshape(-1, 240, 256, 3)[:, 8:232, 8:248]
    frames = [(i, np.ascontiguousarray(f)) for i, f in enumerate(v)]
    print(f"demo video: {len(frames)} snapshots ({len(frames) / fps:.0f} s)", flush=True)
    return frames, [feat(f) for _, f in frames], fps


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--agent", choices=["dry", "grok", "claude", "openai", "gemini"], default="dry")
    ap.add_argument("--model", default=os.environ.get("GROK_MODEL", "grok-4.7"))
    ap.add_argument("--max-calls", type=int, default=50)
    ap.add_argument("--budget-usd", type=float, default=5.0, help="stop when estimated spend reaches this")
    ap.add_argument("--run", default=None, help="run name (default: <agent>-<timestamp>)")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--list-models", action="store_true")
    ap.add_argument("--demo", default=None, help="human run.json or screen-recording .mp4/.mov: show the model what the human did at the most similar spot")
    ap.add_argument("--resume-log", default=None, help="console log of an earlier run: replay its button presses first, then continue with the agent")
    a = ap.parse_args(); load_env(); random.seed(a.seed)
    if a.list_models:
        [print(m["id"], m.get("input_modalities"), m.get("prompt_text_token_price"), m.get("completion_text_token_price")) for m in xai("/language-models")["models"]]; return
    if a.agent == "grok" and not os.environ.get("XAI_API_KEY"): sys.exit("XAI_API_KEY missing in repo-root .env")
    if a.agent == "claude":
        if not os.environ.get("ANTHROPIC_API_KEY"): sys.exit("ANTHROPIC_API_KEY missing in repo-root .env")
        if a.model.startswith("grok"): a.model = "claude-opus-5-5"
    if a.agent in ("openai", "gemini") and a.model.startswith("grok"): a.model = {"openai": "gpt-6.2-astra", "gemini": "gemini-4-argon"}[a.agent]
    agent = (GrokAgent(a.model) if a.agent == "grok" else ClaudeAgent(a.model) if a.agent == "claude"
             else CompatAgent(a.agent, a.model) if a.agent in ("openai", "gemini") else DryAgent())
    name = a.run or f"{a.agent}-{time.strftime('%Y%m%d-%H%M%S')}"
    out = os.path.join(H, "results", name); os.makedirs(out, exist_ok=True)
    feat = lambda o: np.asarray(Image.fromarray(o[32:224]).convert("L").resize((32, 24)), dtype=float)
    demo_video = bool(a.demo) and a.demo.lower().endswith((".mp4", ".mov", ".mkv"))
    if demo_video: (demo_frames, demo_feats, demo_fps), demo_inputs = build_demo_video(a.demo, feat), []
    else: demo_frames, demo_feats, demo_inputs = build_demo(a.demo, feat) if a.demo else ([], [], [])
    env = retro.make(GAME, state=STATE, inttype=retro.data.Integrations.ALL, use_restricted_actions=retro.Actions.ALL)
    obs, info = env.reset(); B = {b: i for i, b in enumerate(env.buttons)}
    vid = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{obs.shape[1]}x{obs.shape[0]}", "-r", "60", "-i", "-",
                            "-vf", "scale=iw*4:ih*4:flags=neighbor", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", os.path.join(out, "replay.mp4")], stdin=subprocess.PIPE)
    wav = wave.open(os.path.join(out, "audio.wav"), "wb"); wav.setnchannels(2); wav.setsampwidth(2); wav.setframerate(int(env.em.get_audio_rate()))
    def rec(o):
        vid.stdin.write(o.tobytes()); wav.writeframes(np.asarray(env.em.get_audio(), dtype=np.int16).tobytes())
    log, recent, spent, frame = [], [], 0.0, 0
    scenery = lambda o: np.asarray(Image.fromarray(o[150:224]).convert("L").resize((48, 8)), dtype=float)   # floor/scenery strip: changes when the camera scrolls
    marks = []
    def demo_hint(o):
        nonlocal_pos = demo_pos_box[0]
        lo, hi = max(0, nonlocal_pos - 150), min(len(demo_feats), nonlocal_pos + 200)
        if lo >= hi: return None
        f = feat(o); d = [np.abs(demo_feats[j] - f).mean() for j in range(lo, hi)]
        j = lo + int(np.argmin(d)); demo_pos_box[0] = j
        if demo_video:   # strip: human now | +1 s | +2 s
            k1, k2 = min(len(demo_frames) - 1, j + demo_fps), min(len(demo_frames) - 1, j + 2 * demo_fps)
            gap = np.full((224, 4, 3), 255, np.uint8)
            strip = np.concatenate([demo_frames[j][1], gap, demo_frames[k1][1], gap, demo_frames[k2][1]], axis=1)
            return strip, ("Three frames side by side: the human at the spot most similar to yours (left), 1 second later (middle), 2 seconds later (right). "
                           "Ryu is the purple/blue ninja. Follow the route the human took: where they jumped, which wall they climbed, where they landed. "
                           "Your exact position may differ a little.")
        i0 = demo_frames[j][0]; nxt = demo_inputs[i0:i0 + 60]
        runs, cur, cnt = [], None, 0
        for k in nxt:
            if k == cur: cnt += 1
            else:
                if cur is not None: runs.append(f"{cur or 'nothing'} x{cnt}")
                cur, cnt = k, 1
        runs.append(f"{cur or 'nothing'} x{cnt}")
        return demo_frames[j][1], "Over the next second the human held: " + ", ".join(runs) + " (frames). Use it as a hint for what works here; your own position may differ."
    demo_pos_box = [0]
    hud = lambda o: o[8:16, 160:192].max(axis=2) > 100     # "1-1" act digits in the HUD, used to detect act changes
    stage_digit = lambda o: o[8:16, 160:168].max(axis=2) > 100   # first digit = stage number; changes when the Stage 1 boss is dead
    hud0, stage0 = hud(obs), stage_digit(obs)
    damage, deaths, last_hp, last_lives, cleared_at = 0, 0, info.get("health", 16), info.get("lives", 2), None
    act_changes, lives0 = [], info.get("lives", 2)
    os.makedirs(os.path.join(out, "frames"), exist_ok=True)
    if a.resume_log:          # replay the earlier part of the run so the agent continues from where it was stopped
        for line in open(a.resume_log):
            m = re.match(r"#\s*\d+ f\s*\d+ hp\s*\d+ lives-?\d+\s+(\S+) x(\d+)\s+\$([\d.]+)", line)
            if not m: continue
            btn = [] if m.group(1) == "wait" else m.group(1).split("+"); spent = float(m.group(3))
            act = np.zeros(len(env.buttons), dtype=np.int8)
            for b in btn: act[B[b]] = 1
            for _ in range(int(m.group(2))):
                obs, rew, term, trunc, info = env.step(act); frame += 1; rec(obs)
                hp, lv = info.get("health", 0), info.get("lives", 0)
                if lv < last_lives: deaths += 1; damage += last_hp
                elif hp < last_hp: damage += last_hp - hp
                last_hp, last_lives = hp, lv
            recent.append(f"{'+'.join(btn) or 'wait'} x{m.group(2)}"); marks.append(scenery(obs))
        print(f"resumed {len(recent)} decisions, frame {frame}, spent ${spent:.3f}", flush=True)
        if a.demo:   # the demo window only slides forward step by step; after a resume, find the spot in the whole recording once
            f0 = feat(obs); demo_pos_box[0] = int(np.argmin([np.abs(x - f0).mean() for x in demo_feats]))
            print(f"demo position after resume: snapshot {demo_pos_box[0]}", flush=True)
    for call in range(a.max_calls):
        stuck = 0
        while stuck < len(marks) - 1 and np.abs(marks[-1] - marks[-2 - stuck]).mean() < 6: stuck += 1
        warn = f" WARNING: the screen has not scrolled for your last {stuck} moves; what you are doing is not working. Try a clearly different move (see the wall/pillar rule)." if stuck >= 6 else ""
        status = f"Damage taken so far {damage}. Health {info.get('health')}/16, lives {info.get('lives')}, score {info.get('score')}, frame {frame}. Your last moves: {recent[-8:]}.{warn}"
        hint = demo_hint(obs) if a.demo else None
        # API errors: retry with backoff while the game stays paused (never let the timer run on a failed call)
        for attempt in range(12):
            try: txt, meta = agent.act(obs, status, hint); break
            except Exception as e:
                print(f"  api error (attempt {attempt + 1}): {repr(e)[:160]}", flush=True)
                time.sleep(min(300, 10 * 2 ** attempt))
        else:
            print("API down for too long; stopping (resume later with --resume-log)", flush=True); break
        btn, n, why, ok = parse(txt)
        pr = PRICES.get(a.model, {"in": 2.0, "out": 6.0})
        cost = (meta["in"] * pr["in"] + meta["out"] * pr["out"]) / 1e6 if a.agent != "dry" else 0.0
        spent += cost
        act = np.zeros(len(env.buttons), dtype=np.int8)
        for b in btn: act[B[b]] = 1
        if call % 10 == 0: Image.fromarray(obs).save(os.path.join(out, "frames", f"call{call:04d}.png"))
        if call % 10 == 0 and hint: Image.fromarray(np.concatenate([np.pad(obs, ((0, 0), (0, hint[0].shape[1] - obs.shape[1] if hint[0].shape[1] > obs.shape[1] else 0), (0, 0))), hint[0]], axis=0)).save(os.path.join(out, "frames", f"call{call:04d}_demo.png"))
        done = False
        for _ in range(n):
            obs, rew, term, trunc, info = env.step(act); frame += 1
            rec(obs)
            hp, lv = info.get("health", 0), info.get("lives", 0)
            if lv < last_lives: deaths += 1; damage += last_hp
            elif hp < last_hp: damage += last_hp - hp
            last_hp, last_lives = hp, lv
            if stage_digit(obs).any() and not np.array_equal(stage_digit(obs), stage0): cleared_at = frame; done = True; break
            if term or trunc: done = True; break
        if hud(obs).any() and not np.array_equal(hud(obs), hud0):
            act_changes.append(frame); hud0 = hud(obs)
        recent.append(f"{'+'.join(btn) or 'wait'} x{n}"); marks.append(scenery(obs))
        log.append({"call": call, "frame": frame, "buttons": btn, "frames": n, "why": why, "parsed": ok, "raw": txt, "info": dict(info), "cost_usd": round(cost, 5), "stuck_warning": stuck >= 6, **meta})
        print(f"#{call:4d} f{frame:6d} hp{info.get('health'):>3} lives{info.get('lives')} {('+'.join(btn) or 'wait'):>12} x{n:<2} ${spent:.3f} {meta.get('sec')}s  {why[:60]}", flush=True)
        if done or info.get("lives", 0) < 0 or spent >= a.budget_usd: break
    if cleared_at:
        for _ in range(240): obs, *_ = env.step(np.zeros(len(env.buttons), dtype=np.int8)); rec(obs)
    vid.stdin.close(); vid.wait(); wav.close()
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", os.path.join(out, "replay.mp4"), "-i", os.path.join(out, "audio.wav"), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", os.path.join(out, "replay_audio.mp4")], check=False)
    summary = {"run": name, "agent": a.agent, "model": a.model if a.agent != "dry" else None, "calls": len(log), "frames": frame,
               "seconds_game": round(frame / 60, 1), "final": dict(info), "cleared_stage1": cleared_at is not None, "clear_frame": cleared_at, "clear_time_sec": round(cleared_at / 60, 2) if cleared_at else None, "damage_taken": damage, "deaths": deaths, "score": info.get("score"), "hud_changes_at_frame": act_changes, "cost_usd": round(spent, 4),
               "tokens_in": sum(x["in"] for x in log), "tokens_out": sum(x["out"] for x in log), "wall_sec": round(sum(x["sec"] for x in log), 1), "prompt": SYSTEM}
    json.dump({"summary": summary, "log": log}, open(os.path.join(out, "run.json"), "w"), indent=1, ensure_ascii=False)
    print(json.dumps(summary, indent=1)[:1500])


if __name__ == "__main__":
    main()
