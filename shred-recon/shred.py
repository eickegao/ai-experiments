#!/usr/bin/env python3
"""Simulated cross-cut shredder: cut the four pages into rectangles, mix them, scatter them face-up
on a wooden tray at random angles, and render one overhead "scan". Also writes the ground truth.

  python3 shred.py --level coarse [--seed 1] [--docs 4]
  levels (strip width x length, mm):  coarse 12x60 · p4 4x40 (DIN 66399 P-4) · p5 2x15 (P-5)

Outputs out/<level>/tray.png (what the models get), out/<level>/truth.json (never shown to models),
out/<level>/preview.jpg (downscaled, for humans).
"""
import argparse, json, math, os, random
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
PX = 8
LEVELS = {"coarse": (12, 60), "p4": (4, 40), "p5": (2, 15)}
DOCS = ["doc1_invoice", "doc2_letter", "doc3_photo", "doc4_doodle"]


def corners(cx, cy, w, h, a):
    c, s = math.cos(a), math.sin(a)
    return [(cx + x * c - y * s, cy + x * s + y * c) for x, y in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]


def overlap(p, q):
    """Separating-axis test for two convex quads."""
    for poly in (p, q):
        for i in range(4):
            x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % 4]; nx, ny = y2 - y1, x1 - x2
            a = [x * nx + y * ny for x, y in p]; b = [x * nx + y * ny for x, y in q]
            if max(a) < min(b) or max(b) < min(a): return False
    return True


def wood(size, rnd):
    w, h = size; im = Image.new("RGB", (w // 8, h // 8))
    px = im.load()
    for y in range(im.height):
        base = 150 + int(18 * math.sin(y / 5.0)) + rnd.randint(-6, 6)
        for x in range(im.width):
            g = base + int(10 * math.sin((x + 3 * math.sin(y / 9.0)) / 23.0)) + rnd.randint(-5, 5)
            px[x, y] = (min(255, g + 28), max(0, g - 22), max(0, g - 70))
    return im.resize(size, Image.BICUBIC).filter(ImageFilter.GaussianBlur(2))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--level", default="coarse", choices=LEVELS); ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--docs", type=int, default=4); ap.add_argument("--fill", type=float, default=0.30, help="target share of the tray covered by paper")
    a = ap.parse_args(); rnd = random.Random(a.seed)
    sw, sl = LEVELS[a.level]; pieces = []
    for name in DOCS[: a.docs]:
        page = Image.open(os.path.join(HERE, "docs_src", name + ".png")).convert("RGB")
        for r, y in enumerate(range(0, page.height, sl * PX)):
            for c, x in enumerate(range(0, page.width, sw * PX)):
                box = (x, y, min(x + sw * PX, page.width), min(y + sl * PX, page.height))
                pieces.append({"doc": name, "row": r, "col": c, "box": box, "img": page.crop(box)})
    rnd.shuffle(pieces)
    area = sum(p["img"].width * p["img"].height for p in pieces)
    side = int(math.sqrt(area / a.fill)); margin = 40 * PX; W = H = side + 2 * margin
    cell = max(sw, sl) * PX; grid = {}
    for i, p in enumerate(pieces):
        w, h = p["img"].size
        for _ in range(20000):
            cx, cy, ang = rnd.uniform(margin, W - margin), rnd.uniform(margin, H - margin), rnd.uniform(0, 2 * math.pi)
            poly = corners(cx, cy, w + 10, h + 10, ang); gx, gy = int(cx // cell), int(cy // cell)
            if all(not overlap(poly, q) for dx in (-1, 0, 1) for dy in (-1, 0, 1) for q in grid.get((gx + dx, gy + dy), [])):
                grid.setdefault((gx, gy), []).append(poly); p.update(cx=cx, cy=cy, angle=ang); break
        else:
            raise SystemExit("tray too crowded: lower --fill")
    tray = wood((W, H), rnd)
    for p in pieces:
        im = p["img"].convert("RGBA"); deg = -math.degrees(p["angle"])
        rot = im.rotate(deg, expand=True, resample=Image.BICUBIC)
        sh = Image.new("RGBA", rot.size, (0, 0, 0, 0)); sh.paste((0, 0, 0, 90), mask=rot.split()[3]); sh = sh.filter(ImageFilter.GaussianBlur(5))
        x, y = int(p["cx"] - rot.width / 2), int(p["cy"] - rot.height / 2)
        tray.paste(sh, (x + 6, y + 8), sh); tray.paste(rot, (x, y), rot)
    out = os.path.join(HERE, "out", a.level); os.makedirs(out, exist_ok=True)
    tray.save(os.path.join(out, "tray.png"))
    pv = tray.copy(); pv.thumbnail((2400, 2400)); pv.save(os.path.join(out, "preview.jpg"), quality=88)
    truth = {"level": a.level, "strip_mm": [sw, sl], "px_per_mm": PX, "seed": a.seed, "tray_px": [W, H],
             "pieces": [{"id": i, "doc": p["doc"], "row": p["row"], "col": p["col"], "box": p["box"], "cx": round(p["cx"], 1), "cy": round(p["cy"], 1), "angle_rad": round(p["angle"], 4)} for i, p in enumerate(pieces)]}
    json.dump(truth, open(os.path.join(out, "truth.json"), "w"))
    print(f"{a.level}: {len(pieces)} pieces, tray {W}x{H}px ({W / PX / 10:.0f}x{H / PX / 10:.0f} cm) -> {out}")


if __name__ == "__main__":
    main()
