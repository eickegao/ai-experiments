#!/usr/bin/env python3
"""Rebuild a replay (video + game audio) from a run's console log, while the run is still going.

The emulator is deterministic, so replaying the same button presses from Stage1.state gives the same game.
  python replay_log.py results/grok47-stage1.log results/grok47-stage1/preview.mp4
"""
import os, re, subprocess, sys, wave, warnings; warnings.filterwarnings("ignore")
import numpy as np, stable_retro as retro

H = os.path.dirname(os.path.abspath(__file__))
retro.data.Integrations.add_custom_path(os.path.join(H, "integration"))
GAME = "NinjaGaiden2CN-Nes"
log, out = sys.argv[1], sys.argv[2]
steps = []
for line in open(log):
    m = re.match(r"#\s*\d+ f\s*\d+ hp\s*\d+ lives-?\d+\s+(\S+) x(\d+)", line)
    if m: steps.append(([] if m.group(1) == "wait" else m.group(1).split("+"), int(m.group(2))))
env = retro.make(GAME, state=os.path.join(H, "integration", GAME, "Stage1.state"), inttype=retro.data.Integrations.ALL, use_restricted_actions=retro.Actions.ALL)
obs, _ = env.reset(); B = {b: i for i, b in enumerate(env.buttons)}
tmp_v, tmp_a = out + ".v.mp4", out + ".wav"
vid = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{obs.shape[1]}x{obs.shape[0]}", "-r", "60", "-i", "-",
                        "-vf", "scale=iw*4:ih*4:flags=neighbor", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", tmp_v], stdin=subprocess.PIPE)
wav = wave.open(tmp_a, "wb"); wav.setnchannels(2); wav.setsampwidth(2); wav.setframerate(int(env.em.get_audio_rate()))
n_frames = 0
for btn, n in steps:
    a = np.zeros(len(env.buttons), dtype=np.int8)
    for b in btn: a[B[b]] = 1
    for _ in range(n):
        obs, *_ = env.step(a); n_frames += 1
        vid.stdin.write(obs.tobytes()); wav.writeframes(np.asarray(env.em.get_audio(), dtype=np.int16).tobytes())
vid.stdin.close(); vid.wait(); wav.close()
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", tmp_v, "-i", tmp_a, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", out], check=True)
os.remove(tmp_v); os.remove(tmp_a)
print(f"{len(steps)} decisions, {n_frames} frames ({n_frames / 60:.1f} s) -> {out}")
