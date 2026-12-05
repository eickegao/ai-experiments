#!/usr/bin/env python3
"""Human baseline: play Stage 1 with the keyboard in the same emulator, from the same save state, scored the same way.

Every frame's buttons are recorded, so the run can be replayed exactly (video + game audio) and used as a
"how a human plays it" demo for the AI.

  python play_human.py                    # play; window is 4x size, game sound on
  python play_human.py --name eric-try2   # results/human-eric-try2/

Keys: arrows = move/climb, X = jump (A), Z = sword (B), UP+Z = ninja art, Enter = pause (START),
      Esc = stop and save, F5 = save a state here (for picking a later starting point).
Gamepad (any SDL-recognised pad, e.g. Xbox / PlayStation / Switch Pro / 8BitDo; plug in or pair before starting):
      D-pad or left stick = move, bottom/top face button = jump (A), left/right face button = sword (B), Start = pause,
      Back/Select = stop and save. Keyboard keeps working alongside.
The run also stops by itself when the Stage 1 boss dies (stage digit in the HUD changes) or on game over.
"""
import argparse, gzip, json, os, subprocess, sys, time, wave, warnings
warnings.filterwarnings("ignore")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
os.environ.setdefault("SDL_JOYSTICK_HIDAPI", "0")   # macOS: generic USB pads (e.g. "USB Gamepad" 0079:0011) only show up through the IOKit driver
import numpy as np, pygame, stable_retro as retro

H = os.path.dirname(os.path.abspath(__file__))
retro.data.Integrations.add_custom_path(os.path.join(H, "integration"))
GAME = "NinjaGaiden2CN-Nes"
STATE = os.path.join(H, "integration", GAME, "Stage1.state")
KEYS = {pygame.K_LEFT: "LEFT", pygame.K_RIGHT: "RIGHT", pygame.K_UP: "UP", pygame.K_DOWN: "DOWN",
        pygame.K_x: "A", pygame.K_z: "B", pygame.K_RETURN: "START"}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--name", default=time.strftime("%Y%m%d-%H%M%S"))
    ap.add_argument("--scale", type=int, default=4)
    ap.add_argument("--max-frames", type=int, default=0, help="stop after N frames (smoke test)")
    a = ap.parse_args()
    out = os.path.join(H, "results", "human-" + a.name); os.makedirs(out, exist_ok=True)
    env = retro.make(GAME, state=STATE, inttype=retro.data.Integrations.ALL, use_restricted_actions=retro.Actions.ALL)
    obs, info = env.reset(); B = {b: i for i, b in enumerate(env.buttons)}
    rate = int(env.em.get_audio_rate())
    pygame.mixer.pre_init(rate, -16, 2, 512); pygame.init()
    h, w = obs.shape[:2]
    screen = pygame.display.set_mode((w * a.scale, h * a.scale)); pygame.display.set_caption("Ninja Gaiden II — human run (Esc to stop)")
    clock, chan = pygame.time.Clock(), pygame.mixer.Channel(0)
    from pygame._sdl2 import controller as sdlc
    sdlc.init(); pad = None
    for _ in range(20): pygame.event.pump(); time.sleep(0.05)   # let SDL enumerate USB pads
    for i in range(pygame.joystick.get_count()):
        if sdlc.is_controller(i) and pygame.joystick.Joystick(i).get_name() != "USB Gamepad": pad = sdlc.Controller(i); print("gamepad:", pad.name, flush=True); break
    raw = None   # generic SNES-style USB pad (0079:0011): SDL decodes it wrongly on macOS, so read its HID reports directly
    try:
        import hid
        if hid.enumerate(0x0079, 0x0011):
            raw = hid.device(); raw.open(0x0079, 0x0011); raw.set_nonblocking(True); raw_last = [1, 127, 127, 127, 127, 15, 0, 0]
            pad = None; print("gamepad: USB Gamepad (raw HID)", flush=True)
    except Exception as e: print("raw HID pad not available:", e, flush=True)
    if raw is None and pad is None and pygame.joystick.get_count():
        pad = pygame.joystick.Joystick(0); print("gamepad (raw joystick):", pad.get_name(), flush=True)
    if pad is None and raw is None: print("no gamepad found; keyboard only", flush=True)
    def pad_buttons():
        nonlocal raw_last
        if raw is not None:
            while True:   # drain to the newest report
                r = raw.read(64)
                if not r: break
                raw_last = r
            r, out = raw_last, set()
            # mapped with the user's pad on 2026-12-04: byte3 = X axis, byte4 = Y axis (0 / 127 / 255), byte5 high bits = face
            # buttons (0x20 = jump, 0x40 = sword, as the user asked), byte6: 0x20 = Start, 0x10 = Select
            if r[3] < 64: out.add("LEFT")
            if r[3] > 192: out.add("RIGHT")
            if r[4] < 64: out.add("UP")
            if r[4] > 192: out.add("DOWN")
            if r[5] & 0x20: out.add("A")   # swapped at the user's request after the first try
            if r[5] & 0x40: out.add("B")
            if r[6] & 0x20: out.add("START")
            return out, bool(r[6] & 0x10)
        if pad is None: return set(), False
        out = set()
        if isinstance(pad, sdlc.Controller):
            g = pad.get_button; ax = pad.get_axis
            if g(pygame.CONTROLLER_BUTTON_DPAD_LEFT) or ax(pygame.CONTROLLER_AXIS_LEFTX) < -16000: out.add("LEFT")
            if g(pygame.CONTROLLER_BUTTON_DPAD_RIGHT) or ax(pygame.CONTROLLER_AXIS_LEFTX) > 16000: out.add("RIGHT")
            if g(pygame.CONTROLLER_BUTTON_DPAD_UP) or ax(pygame.CONTROLLER_AXIS_LEFTY) < -16000: out.add("UP")
            if g(pygame.CONTROLLER_BUTTON_DPAD_DOWN) or ax(pygame.CONTROLLER_AXIS_LEFTY) > 16000: out.add("DOWN")
            if g(pygame.CONTROLLER_BUTTON_A) or g(pygame.CONTROLLER_BUTTON_Y): out.add("A")
            if g(pygame.CONTROLLER_BUTTON_X) or g(pygame.CONTROLLER_BUTTON_B): out.add("B")
            if g(pygame.CONTROLLER_BUTTON_START): out.add("START")
            return out, bool(g(pygame.CONTROLLER_BUTTON_BACK))
        j = pad   # raw joystick fallback: hat 0 + stick for directions, buttons 0/3 jump, 1/2 sword
        hx, hy = j.get_hat(0) if j.get_numhats() else (0, 0)
        x = j.get_axis(0) if j.get_numaxes() else 0; y = j.get_axis(1) if j.get_numaxes() > 1 else 0
        if hx < 0 or x < -0.5: out.add("LEFT")
        if hx > 0 or x > 0.5: out.add("RIGHT")
        if hy > 0 or y < -0.5: out.add("UP")
        if hy < 0 or y > 0.5: out.add("DOWN")
        b = lambda k: j.get_numbuttons() > k and j.get_button(k)
        if b(0) or b(3): out.add("A")
        if b(1) or b(2): out.add("B")
        return out, False
    stage_digit = lambda o: o[8:16, 160:168].max(axis=2) > 100
    stage0 = stage_digit(obs)
    inputs, damage, deaths, last_hp, last_lives, cleared_at, frame, saves = [], 0, 0, info.get("health", 16), info.get("lives", 2), None, 0, []
    audio = []
    running = True
    while running:
        for e in pygame.event.get():
            if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE): running = False
            if e.type == pygame.KEYDOWN and e.key == pygame.K_F5:
                p = os.path.join(out, f"save_f{frame}.state"); open(p, "wb").write(gzip.compress(env.em.get_state())); saves.append(p)
        held = pygame.key.get_pressed()
        pb, quit_pad = pad_buttons()
        if quit_pad: running = False
        btn = sorted(set(n for k, n in KEYS.items() if held[k]) | pb, key=["UP", "DOWN", "LEFT", "RIGHT", "A", "B", "START"].index)
        act = np.zeros(len(env.buttons), dtype=np.int8)
        for b in btn: act[B[b]] = 1
        obs, rew, term, trunc, info = env.step(act); frame += 1
        inputs.append("+".join(btn))
        snd = np.asarray(env.em.get_audio(), dtype=np.int16); audio.append(snd)
        if snd.size:
            s = pygame.sndarray.make_sound(np.ascontiguousarray(snd.reshape(-1, 2)))
            if chan.get_busy(): chan.queue(s)
            else: chan.play(s)
        hp, lv = info.get("health", 0), info.get("lives", 0)
        if lv < last_lives: deaths += 1; damage += last_hp
        elif hp < last_hp: damage += last_hp - hp
        last_hp, last_lives = hp, lv
        if stage_digit(obs).any() and not np.array_equal(stage_digit(obs), stage0): cleared_at = frame; running = False
        if term or trunc or lv < 0 or (a.max_frames and frame >= a.max_frames): running = False
        surf = pygame.surfarray.make_surface(obs.swapaxes(0, 1))
        screen.blit(pygame.transform.scale(surf, (w * a.scale, h * a.scale)), (0, 0)); pygame.display.flip()
        clock.tick(60)
    pygame.quit()
    summary = {"run": "human-" + a.name, "agent": "human", "frames": frame, "seconds_game": round(frame / 60, 1), "final": dict(info),
               "cleared_stage1": cleared_at is not None, "clear_frame": cleared_at, "clear_time_sec": round(cleared_at / 60, 2) if cleared_at else None,
               "damage_taken": damage, "deaths": deaths, "score": info.get("score"), "save_states": saves}
    json.dump({"summary": summary, "inputs": inputs}, open(os.path.join(out, "run.json"), "w"))
    print(json.dumps(summary, indent=1))
    # Replay video with game audio, same format as the AI runs
    subprocess.run([sys.executable, os.path.join(H, "replay_inputs.py"), os.path.join(out, "run.json"), os.path.join(out, "replay_audio.mp4")], check=False)


if __name__ == "__main__":
    main()
