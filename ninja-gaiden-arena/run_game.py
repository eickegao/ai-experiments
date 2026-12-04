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
PRICES = {"grok-4.7": {"in": 2.0, "out": 6.0}, "grok-4.6": {"in": 2.0, "out": 6.0}, "grok-4.3": {"in": 1.25, "out": 2.5}}   # from GET /v1/language-models, 2026-12-04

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
    def act(self, obs, status):
        content = [{"type": "image_url", "image_url": {"url": "data:image/png;base64," + png_b64(obs), "detail": "high"}},
                   {"type": "text", "text": status}]
        t0 = time.time()
        r = xai("/chat/completions", {"model": self.model, "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": content}], "temperature": 0.3})
        txt = r["choices"][0]["message"]["content"] or ""
        u = r.get("usage", {})
        return txt, {"in": u.get("prompt_tokens", 0), "out": u.get("completion_tokens", 0) + (u.get("completion_tokens_details") or {}).get("reasoning_tokens", 0), "sec": round(time.time() - t0, 2), "usage": u}


class DryAgent:
    """Free scripted baseline: walk right, jump now and then, slash now and then."""
    def act(self, obs, status):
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


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--agent", choices=["dry", "grok"], default="dry")
    ap.add_argument("--model", default=os.environ.get("GROK_MODEL", "grok-4.7"))
    ap.add_argument("--max-calls", type=int, default=50)
    ap.add_argument("--budget-usd", type=float, default=5.0, help="stop when estimated spend reaches this")
    ap.add_argument("--run", default=None, help="run name (default: <agent>-<timestamp>)")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--list-models", action="store_true")
    ap.add_argument("--resume-log", default=None, help="console log of an earlier run: replay its button presses first, then continue with the agent")
    a = ap.parse_args(); load_env(); random.seed(a.seed)
    if a.list_models:
        [print(m["id"], m.get("input_modalities"), m.get("prompt_text_token_price"), m.get("completion_text_token_price")) for m in xai("/language-models")["models"]]; return
    if a.agent == "grok" and not os.environ.get("XAI_API_KEY"): sys.exit("XAI_API_KEY missing in repo-root .env")
    agent = GrokAgent(a.model) if a.agent == "grok" else DryAgent()
    name = a.run or f"{a.agent}-{time.strftime('%Y%m%d-%H%M%S')}"
    out = os.path.join(H, "results", name); os.makedirs(out, exist_ok=True)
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
    for call in range(a.max_calls):
        stuck = 0
        while stuck < len(marks) - 1 and np.abs(marks[-1] - marks[-2 - stuck]).mean() < 6: stuck += 1
        warn = f" WARNING: the screen has not scrolled for your last {stuck} moves; what you are doing is not working. Try a clearly different move (see the wall/pillar rule)." if stuck >= 6 else ""
        status = f"Damage taken so far {damage}. Health {info.get('health')}/16, lives {info.get('lives')}, score {info.get('score')}, frame {frame}. Your last moves: {recent[-8:]}.{warn}"
        try: txt, meta = agent.act(obs, status)
        except Exception as e: txt, meta = "", {"in": 0, "out": 0, "sec": 0, "error": repr(e)[:300]}
        btn, n, why, ok = parse(txt)
        pr = PRICES.get(a.model, {"in": 2.0, "out": 6.0})
        cost = (meta["in"] * pr["in"] + meta["out"] * pr["out"]) / 1e6 if a.agent == "grok" else 0.0
        spent += cost
        act = np.zeros(len(env.buttons), dtype=np.int8)
        for b in btn: act[B[b]] = 1
        if call % 10 == 0: Image.fromarray(obs).save(os.path.join(out, "frames", f"call{call:04d}.png"))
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
    summary = {"run": name, "agent": a.agent, "model": a.model if a.agent == "grok" else None, "calls": len(log), "frames": frame,
               "seconds_game": round(frame / 60, 1), "final": dict(info), "cleared_stage1": cleared_at is not None, "clear_frame": cleared_at, "clear_time_sec": round(cleared_at / 60, 2) if cleared_at else None, "damage_taken": damage, "deaths": deaths, "score": info.get("score"), "hud_changes_at_frame": act_changes, "cost_usd": round(spent, 4),
               "tokens_in": sum(x["in"] for x in log), "tokens_out": sum(x["out"] for x in log), "wall_sec": round(sum(x["sec"] for x in log), 1), "prompt": SYSTEM}
    json.dump({"summary": summary, "log": log}, open(os.path.join(out, "run.json"), "w"), indent=1, ensure_ascii=False)
    print(json.dumps(summary, indent=1)[:1500])


if __name__ == "__main__":
    main()
