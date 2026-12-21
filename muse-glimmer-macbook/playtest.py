#!/usr/bin/env python3
"""Play a generated Snake game in real Chrome and check every requirement from the prompt.

  python3 playtest.py results/<run> --head 34,197,94

The game file is loaded unmodified. The bot only looks at canvas pixels (head colour, green body, red food)
and the #score / #best / #overlay elements, then presses real keys. It records a video of the session
(playtest.webm) and writes playtest.json with one pass/fail per requirement.
Needs: pip install playwright, and Google Chrome installed.
"""
import argparse, json, os, shutil, sys, time
from collections import deque
from playwright.sync_api import sync_playwright

N = 20  # both games use a 20 x 20 grid

GRID_JS = """(n) => {
  const c = document.getElementById('game') || document.querySelector('canvas');
  const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data, s = c.width / n, out = [];
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
    const px = Math.floor(x * s + 4), py = Math.floor(y * s + s / 2), i = (py * c.width + px) * 4;
    out.push([d[i], d[i + 1], d[i + 2]]);
  }
  return out;
}"""
HUD_JS = """() => {
  const t = id => { const e = document.getElementById(id); return e ? e.textContent.trim() : null; };
  const o = document.getElementById('overlay');
  return { score: parseInt(t('score')), best: parseInt(t('best')),
           overlay: o ? !o.classList.contains('hidden') && getComputedStyle(o).display !== 'none' && getComputedStyle(o).visibility !== 'hidden' && getComputedStyle(o).opacity !== '0' : null,
           overlayText: o ? o.innerText.replace(/\\s+/g, ' ').trim() : null };
}"""
KEYS = {(1, 0): "ArrowRight", (-1, 0): "ArrowLeft", (0, 1): "ArrowDown", (0, -1): "ArrowUp"}
WASD = {(1, 0): "d", (-1, 0): "a", (0, 1): "s", (0, -1): "w"}


class Bot:
    def __init__(self, page, head_rgb):
        self.page, self.head_rgb = page, head_rgb

    def look(self):
        cells = self.page.evaluate(GRID_JS, N)
        head, food, body = None, None, set()
        for i, (r, g, b) in enumerate(cells):
            p = (i % N, i // N)
            if max(abs(r - self.head_rgb[0]), abs(g - self.head_rgb[1]), abs(b - self.head_rgb[2])) < 12:
                head = p
                body.add(p)
            elif g > 110 and g > r + 30 and g > b + 30:
                body.add(p)
            elif r > 200 and g < 140 and b < 140:
                food = p
        return head, food, body

    def hud(self):
        return self.page.evaluate(HUD_JS)

    def step_toward(self, head, food, body, cur):
        """BFS to the food around the body; fall back to any free neighbour."""
        prev, q = {head: None}, deque([head])
        while q:
            p = q.popleft()
            if p == food:
                break
            for d in KEYS:
                nx = (p[0] + d[0], p[1] + d[1])
                if nx in prev or not (0 <= nx[0] < N and 0 <= nx[1] < N) or nx in body:
                    continue
                if p == head and cur and d == (-cur[0], -cur[1]):
                    continue
                prev[nx] = p
                q.append(nx)
        if food in prev:
            p = food
            while prev[p] != head:
                p = prev[p]
            return (p[0] - head[0], p[1] - head[1])
        for d in KEYS:
            nx = (head[0] + d[0], head[1] + d[1])
            if 0 <= nx[0] < N and 0 <= nx[1] < N and nx not in body and not (cur and d == (-cur[0], -cur[1])):
                return d
        return cur

    def play(self, target_score, keymap, max_s=120):
        """Steer to food until the score reaches target. Returns step timings and whether the game ended early."""
        t0, last_head, cur, steps, lengths = time.time(), None, (1, 0), [], []
        while time.time() - t0 < max_s:
            h = self.hud()
            if h["overlay"]:
                return {"reached": False, "steps": steps, "lengths": lengths, "died": True}
            if h["score"] >= target_score:
                return {"reached": True, "steps": steps, "lengths": lengths, "died": False}
            head, food, body = self.look()
            if head and head != last_head:
                if last_head:
                    cur = (head[0] - last_head[0], head[1] - last_head[1])
                    steps.append((time.time(), h["score"]))
                    lengths.append(len(body))
                last_head = head
                if food:
                    d = self.step_toward(head, food, body, cur)
                    if d and d != cur:
                        self.page.keyboard.press(keymap[d])
            time.sleep(0.012)
        return {"reached": False, "steps": steps, "lengths": lengths, "died": False}

    def wait_overlay(self, want, max_s=15):
        t0 = time.time()
        while time.time() - t0 < max_s:
            if self.hud()["overlay"] == want:
                return True
            time.sleep(0.05)
        return False


def interval(steps, score):
    ts = [t for t, s in steps if s == score]
    gaps = [b - a for a, b in zip(ts, ts[1:])]
    gaps = sorted(g for g in gaps if g < 1)
    return round(gaps[len(gaps) // 2] * 1000) if len(gaps) >= 3 else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("--head", required=True, help="head colour as r,g,b")
    ap.add_argument("--target", type=int, default=100)
    a = ap.parse_args()
    run = os.path.abspath(a.run)
    game = os.path.join(run, "game.html")
    checks, errors = {}, []
    with sync_playwright() as p:
        br = p.chromium.launch(channel="chrome", headless=True)
        ctx = br.new_context(viewport={"width": 1280, "height": 720}, record_video_dir=run, record_video_size={"width": 1280, "height": 720})
        page = ctx.new_page()
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.goto("file://" + game)
        time.sleep(1.5)
        bot = Bot(page, [int(v) for v in a.head.split(",")])
        page.screenshot(path=os.path.join(run, "shot_start.png"))
        checks["loads_without_errors"] = not errors
        checks["drawn_on_canvas"] = page.evaluate("() => !!document.querySelector('canvas')")

        # Game 1: arrow keys, eat up to the target, then turn back into the body.
        page.keyboard.press("Space")
        time.sleep(0.3)
        g1 = bot.play(a.target, KEYS)
        h = bot.hud()
        score1 = h["score"]
        checks["arrow_keys_steer"] = score1 >= 20
        checks["grows_when_eating"] = bool(g1["lengths"]) and max(g1["lengths"]) >= 3 + score1 // 10 - 1
        early, late = interval(g1["steps"], 0), interval(g1["steps"], max(0, score1 - 10))
        checks["speeds_up"] = bool(early and late and late < early)
        speed = {"ms_per_step_at_score_0": early, f"ms_per_step_at_score_{max(0, score1 - 10)}": late}
        page.screenshot(path=os.path.join(run, "shot_playing.png"))
        if not g1["died"]:
            # U-turn into itself: two quick turns, one per step.
            head, _, body = bot.look()
            last = head
            seq = None
            t0 = time.time()
            while time.time() - t0 < 20 and not bot.hud()["overlay"]:
                head, _, body = bot.look()
                if head and head != last:
                    cur = (head[0] - last[0], head[1] - last[1])
                    last = head
                    if seq is None:
                        side = (-cur[1], cur[0])
                        tgt = (head[0] + side[0], head[1] + side[1])
                        if not (0 <= tgt[0] < N and 0 <= tgt[1] < N):
                            side = (cur[1], -cur[0])
                        seq = [side, (-cur[0], -cur[1])]
                    if seq:
                        page.keyboard.press(KEYS[seq.pop(0)])
                time.sleep(0.012)
        died_self = bot.wait_overlay(True, 5)
        time.sleep(0.6)
        h = bot.hud()
        checks["hitting_itself_ends_game"] = bool(died_self) and not g1["died"]
        checks["game_over_screen"] = bool(h["overlay"]) and "over" in (h["overlayText"] or "").lower()
        checks["shows_score_and_best"] = h["score"] is not None and h["best"] is not None and h["best"] >= score1
        over_text = h["overlayText"]
        page.screenshot(path=os.path.join(run, "shot_gameover.png"))
        time.sleep(1.2)

        # Game 2: space restarts, WASD steers, then run straight into a wall.
        page.keyboard.press("Space")
        time.sleep(0.4)
        h2 = bot.hud()
        checks["space_restarts"] = h2["overlay"] is False and h2["score"] == 0
        checks["best_score_kept"] = h2["best"] == max(score1, h2["best"]) and h2["best"] >= score1
        g2 = bot.play(30, WASD, max_s=60)
        checks["wasd_steers"] = bot.hud()["score"] >= 20 or g2["reached"]
        died_wall = bot.wait_overlay(True, 15)  # no more key presses: it keeps going until the wall
        checks["hitting_wall_ends_game"] = bool(died_wall) and not g2["died"]
        time.sleep(1.5)
        page.screenshot(path=os.path.join(run, "shot_gameover_wall.png"))
        video = page.video.path()
        ctx.close()
        br.close()
    shutil.move(video, os.path.join(run, "playtest.webm"))
    out = {"checks": checks, "passed": sum(bool(v) for v in checks.values()), "total": len(checks),
           "score_game1": score1, "speed": speed, "game_over_text": over_text, "page_errors": errors}
    json.dump(out, open(os.path.join(run, "playtest.json"), "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
