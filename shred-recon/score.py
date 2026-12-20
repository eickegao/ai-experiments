#!/usr/bin/env python3
"""Score a working directory against the ground truth.

  python3 score.py <workdir> --level coarse        # prints JSON
  python3 score.py --selftest --level coarse       # oracle / shuffled / blank pages, no model involved

Per piece, after a 2x downscale: d_sub = mean absolute grey difference between the submitted page and the original at
that piece's box (a rim of TRIM px ignored, best of shifts up to 3 px); d_flat = the same difference for a flat patch of the piece's median grey, i.e.
what an empty sheet would score. The piece counts as placed when d_sub <= 0.5 * d_flat + 2. Blank pieces are
interchangeable, so the headline number is over pieces with visible content only (d_flat > CONTENT_MIN); by
construction an empty sheet places none of those.
Submitted pages are matched to originals by the permutation with the highest score. Before counting, each page is
lined up with its original by a shift of whole pieces (up to 3 across, 2 down): blank margin pieces are interchangeable,
so a correct page can come out moved over by a piece, which should not zero it (added 2026-12-20 after GPT's P-4 letter:
visibly complete, one strip to the right, 9/183 under the strict rule).
"""
import argparse, itertools, json, math, os, sys
import numpy as np
from PIL import Image

from task import PAGE_H, PAGE_W, grade_answers

HERE = os.path.dirname(os.path.abspath(__file__))
CONTENT_MIN, SHIFTS, TRIM = 4.0, (-3, -2, -1, 0, 1, 2, 3), 2
DOCS = ["doc1_invoice", "doc2_letter", "doc3_photo", "doc4_doodle"]
Image.MAX_IMAGE_PIXELS = None


def grey(im):
    return np.asarray(im.convert("L").resize((PAGE_W // 2, PAGE_H // 2), Image.BILINEAR), dtype=np.float32)


def load_page(path):
    try:
        im = Image.open(path).convert("RGB")
    except Exception:
        return None, "missing or unreadable"
    note = ""
    if im.size != (PAGE_W, PAGE_H):
        note = f"wrong size {im.size}, resized"; im = im.resize((PAGE_W, PAGE_H), Image.BILINEAR)
    return grey(im), note


def placed(sub, org, box):
    x0, y0, x1, y1 = inner(box)
    o = org[y0:y1, x0:x1]; best = 1e9
    for dy in SHIFTS:
        for dx in SHIFTS:
            a, b, c, d = y0 + dy, y1 + dy, x0 + dx, x1 + dx
            if a < 0 or c < 0 or b > sub.shape[0] or d > sub.shape[1]: continue
            best = min(best, float(np.abs(sub[a:b, c:d] - o).mean()))
    return best <= 0.5 * flat(o) + 2


def moved(a, dx, dy):
    """The page slid by (dx, dy) px; what slides in is filled with the page's median grey."""
    out = np.full_like(a, np.median(a)); h, w = a.shape
    out[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)] = a[max(0, -dy):h + min(0, -dy), max(0, -dx):w + min(0, -dx)]
    return out


def inner(box):
    """Half-resolution box without a TRIM px rim (cut edges pick up tray colour when a piece is rotated back)."""
    x0, y0, x1, y1 = [v // 2 for v in box]
    tx = TRIM if x1 - x0 > 4 * TRIM else 0; ty = TRIM if y1 - y0 > 4 * TRIM else 0
    return x0 + tx, y0 + ty, x1 - tx, y1 - ty


def flat(o):
    return float(np.abs(o - np.median(o)).mean())


def score_pages(pages, truth):
    """pages: list of 4 grey arrays or None."""
    orgs = {d: grey(Image.open(os.path.join(HERE, "docs_src", d + ".png"))) for d in DOCS}
    boxes = {d: [] for d in DOCS}
    for p in truth["pieces"]:
        x0, y0, x1, y1 = inner(p["box"])
        boxes[p["doc"]].append((p["box"], flat(orgs[p["doc"]][y0:y1, x0:x1]) > CONTENT_MIN))
    sw, sl = truth["strip_mm"][0] * truth["px_per_mm"] // 2, truth["strip_mm"][1] * truth["px_per_mm"] // 2
    table = {}                                           # (page index, doc) -> (content placed, all placed, shift)
    for i, sub in enumerate(pages):
        for d in DOCS:
            if sub is None: table[i, d] = (0, 0, (0, 0)); continue
            # blank margin pieces are interchangeable, so a page can come out whole but moved over by a piece or two:
            # line the page up first (best whole-page match over shifts of whole pieces), then count
            kx, ky = min(((kx, ky) for kx in range(-3, 4) for ky in range(-2, 3)), key=lambda k: float(np.abs(moved(sub, k[0] * sw, k[1] * sl) - orgs[d]).mean()))
            cands = []
            for k in {(0, 0), (kx, ky)}:                 # the aligned page never scores below the page as submitted
                al = moved(sub, k[0] * sw, k[1] * sl); hit = [(placed(al, orgs[d], b), c) for b, c in boxes[d]]
                cands.append((sum(h and c for h, c in hit), sum(h for h, _ in hit), k))
            table[i, d] = max(cands)
    best = max(itertools.permutations(range(4)), key=lambda perm: sum(table[perm[j], DOCS[j]][0] for j in range(4)))
    per = {}
    for j, d in enumerate(DOCS):
        n_c = sum(c for _, c in boxes[d]); n = len(boxes[d]); got_c, got, shift = table[best[j], d]
        per[d] = {"submitted_as": f"page{best[j] + 1}.png", "page_shift_pieces": list(shift), "content_pieces": n_c, "content_placed": got_c, "all_pieces": n, "all_placed": got}
    tc, gc = sum(v["content_pieces"] for v in per.values()), sum(v["content_placed"] for v in per.values())
    ta, ga = sum(v["all_pieces"] for v in per.values()), sum(v["all_placed"] for v in per.values())
    return {"content_pct": round(100 * gc / tc, 1), "content_placed": gc, "content_pieces": tc, "all_pct": round(100 * ga / ta, 1), "all_placed": ga, "all_pieces": ta, "per_doc": per}


def score_dir(workdir, level):
    truth = json.load(open(os.path.join(HERE, "out", level, "truth.json")))
    pages, notes = [], {}
    for i in range(1, 5):
        g, note = load_page(os.path.join(workdir, f"page{i}.png")); pages.append(g)
        if note: notes[f"page{i}.png"] = note
    res = score_pages(pages, truth); res["page_notes"] = notes
    try:
        ans = json.load(open(os.path.join(workdir, "answers.json")))
    except Exception as e:
        ans = {}; res["answers_note"] = f"missing or invalid: {type(e).__name__}"
    g = grade_answers(ans); res["answers"] = {k: {"given": str(ans.get(k, ""))[:200] if isinstance(ans, dict) else "", "correct": v} for k, v in g.items()}
    res["answers_correct"], res["answers_total"] = sum(g.values()), len(g)
    return res


def oracle_pages(level, mode, seed=0):
    """Rebuild pages straight from the truth (mode 'oracle'), with pieces swapped at random ('shuffled'), or blank."""
    import random
    truth = json.load(open(os.path.join(HERE, "out", level, "truth.json")))
    tray = Image.open(os.path.join(HERE, "out", level, "tray.png")).convert("RGB")
    pages = {d: Image.new("RGB", (PAGE_W, PAGE_H), "white") for d in DOCS}
    if mode == "blank": return [grey(pages[d]) for d in DOCS]
    ps = truth["pieces"]; src = list(ps)
    if mode == "shuffled":
        random.Random(seed).shuffle(src)
    for dst, s in zip(ps, src):
        w, h = s["box"][2] - s["box"][0], s["box"][3] - s["box"][1]; r = int(math.hypot(w, h) / 2) + 4
        cx, cy = int(round(s["cx"])), int(round(s["cy"]))
        patch = tray.crop((cx - r, cy - r, cx + r, cy + r)).rotate(math.degrees(s["angle_rad"]), resample=Image.BICUBIC)
        piece = patch.crop((r - w // 2, r - h // 2, r - w // 2 + w, r - h // 2 + h))
        dw, dh = dst["box"][2] - dst["box"][0], dst["box"][3] - dst["box"][1]
        pages[dst["doc"]].paste(piece.resize((dw, dh)) if (dw, dh) != (w, h) else piece, tuple(dst["box"][:2]))
    return [grey(pages[d]) for d in DOCS]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("workdir", nargs="?"); ap.add_argument("--level", default="coarse"); ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        truth = json.load(open(os.path.join(HERE, "out", a.level, "truth.json")))
        for mode in ("oracle", "shuffled", "blank"):
            r = score_pages(oracle_pages(a.level, mode), truth)
            print(f"{mode:9s} content {r['content_placed']}/{r['content_pieces']} = {r['content_pct']}%   all {r['all_placed']}/{r['all_pieces']} = {r['all_pct']}%")
        sys.exit()
    print(json.dumps(score_dir(a.workdir, a.level), indent=1))
