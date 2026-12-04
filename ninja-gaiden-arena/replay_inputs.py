#!/usr/bin/env python3
"""Rebuild a video with game audio from a per-frame input list (human runs: run.json "inputs").

  python replay_inputs.py results/human-xxx/run.json results/human-xxx/replay_audio.mp4
"""
import json, os, subprocess, sys, wave, warnings; warnings.filterwarnings("ignore")
import numpy as np, stable_retro as retro

H = os.path.dirname(os.path.abspath(__file__))
retro.data.Integrations.add_custom_path(os.path.join(H, "integration"))
GAME = "NinjaGaiden2CN-Nes"
src, out = sys.argv[1], sys.argv[2]
inputs = json.load(open(src))["inputs"]
env = retro.make(GAME, state=os.path.join(H, "integration", GAME, "Stage1.state"), inttype=retro.data.Integrations.ALL, use_restricted_actions=retro.Actions.ALL)
obs, _ = env.reset(); B = {b: i for i, b in enumerate(env.buttons)}
tv, ta = out + ".v.mp4", out + ".wav"
vid = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{obs.shape[1]}x{obs.shape[0]}", "-r", "60", "-i", "-",
                        "-vf", "scale=iw*4:ih*4:flags=neighbor", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", tv], stdin=subprocess.PIPE)
wav = wave.open(ta, "wb"); wav.setnchannels(2); wav.setsampwidth(2); wav.setframerate(int(env.em.get_audio_rate()))
for k in inputs:
    a = np.zeros(len(env.buttons), dtype=np.int8)
    for b in filter(None, k.split("+")): a[B[b]] = 1
    obs, *_ = env.step(a)
    vid.stdin.write(obs.tobytes()); wav.writeframes(np.asarray(env.em.get_audio(), dtype=np.int16).tobytes())
vid.stdin.close(); vid.wait(); wav.close()
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", tv, "-i", ta, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", out], check=True)
os.remove(tv); os.remove(ta)
print(f"{len(inputs)} frames ({len(inputs) / 60:.1f} s) -> {out}")
