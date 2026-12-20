import numpy as np
from PIL import Image
import cv2, time

t0 = time.time()
img = np.array(Image.open('tray.png'))
dev = np.load('dev.npy')
mask = (dev > 8).astype(np.uint8)
contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
cands = [c for c in contours if cv2.contourArea(c) > 2500]
print('cands', len(cands))

def geometry(contour):
    pts = contour.reshape(-1, 2).astype(np.float64)
    c = pts.mean(0)
    X = pts - c
    evals, evecs = np.linalg.eigh(X.T @ X)
    long_axis = evecs[:, np.argmax(evals)]
    short_axis = np.array([-long_axis[1], long_axis[0]])
    pl = X @ long_axis
    ps = X @ short_axis
    s0, s1 = ps.min(), ps.max()
    band = max(2.5, (s1-s0)*0.18)
    def slope(sel):
        el, es = pl[sel], ps[sel]
        if el.size < 8: return 0.0
        o = np.argsort(el)
        el, es = el[o], es[o]
        n = len(el); lo, hi = int(n*0.1), int(n*0.9)
        el, es = el[lo:hi], es[lo:hi]
        med = np.median(es)
        k = np.abs(es-med) < 4
        el, es = el[k], es[k]
        if el.size < 8: return 0.0
        return np.polyfit(el, es, 1)[0]
    sl = 0.5*(slope(ps <= s0+band) + slope(ps >= s1-band))
    new_long = long_axis + sl*short_axis
    new_long /= np.linalg.norm(new_long)
    new_short = np.array([-new_long[1], new_long[0]])
    pl = (pts-c) @ new_long
    ps = (pts-c) @ new_short
    center = c + new_long*((pl.max()+pl.min())/2) + new_short*((ps.max()+ps.min())/2)
    angle = np.degrees(np.arctan2(new_long[1], new_long[0]))
    return angle, center, float(pl.max()-pl.min()), float(ps.max()-ps.min())

def warp_piece(center, angle, ll, sl, pad=10):
    out_w = int(np.ceil(ll)) + 2*pad
    out_h = int(np.ceil(sl)) + 2*pad
    cx, cy = float(center[0]), float(center[1])
    M = cv2.getRotationMatrix2D((cx, cy), angle, 1.0)
    M[0,2] += out_w/2 - cx
    M[1,2] += out_h/2 - cy
    warped = cv2.warpAffine(img, M, (out_w, out_h), flags=cv2.INTER_LINEAR,
                            borderMode=cv2.BORDER_CONSTANT, borderValue=(180,130,80))
    return warped

def edge_peaks(prof, min_sep, max_sep, prefer):
    peaks = []
    order = np.argsort(prof)[::-1]
    for r in order:
        if prof[r] < 5: break
        if all(abs(int(r)-p) > 3 for p in peaks):
            peaks.append(int(r))
        if len(peaks) >= 12: break
    best = None
    for i in range(len(peaks)):
        for j in range(i+1, len(peaks)):
            a, b = peaks[i], peaks[j]
            if a > b: a, b = b, a
            sep = b - a
            if min_sep <= sep <= max_sep:
                pen = min(abs(sep-p) for p in prefer)
                score = float(prof[a]+prof[b]) - pen*0.4
                if pen <= 3: score += 25
                if best is None or score > best[0]:
                    best = (score, a, b, sep)
    return best

def crop_from_warp(warped):
    gray = warped.astype(np.float32).mean(2)
    H, W = gray.shape
    gy = np.abs(np.diff(gray, axis=0))
    c0, c1 = int(W*0.2), int(W*0.8)
    if c1-c0 < 10: return None
    prof_s = gy[:, c0:c1].mean(1)
    best = edge_peaks(prof_s, 8, 40, [32, 31, 30, 24, 16])
    if best is None: return None
    _, r0, r1, sep = best
    top, bot = r0+1, r1
    if bot-top < 6: return None
    gx = np.abs(np.diff(gray, axis=1))
    ins = 2 if bot-top > 10 else 0
    prof_l = gx[top+ins:bot+1-ins].mean(0)
    best_l = edge_peaks(prof_l, 60, 340, [320, 312, 311, 319])
    if best_l is None: return None
    _, c0e, c1e, sepl = best_l
    left, right = c0e+1, c1e
    piece = warped[top:bot+1, left:right+1].copy()
    return piece

# extract all, with one angle refinement
pieces = []
meta = []  # angle, center, w, h
fails = 0
odd = []
for ci, c in enumerate(cands):
    angle, center, ll, sl = geometry(c)
    if ll > 500 or sl > 80:
        # merged - skip for now
        fails += 1
        odd.append(('big', ll, sl))
        continue
    warped = warp_piece(center, angle, ll, sl)
    piece = crop_from_warp(warped)
    if piece is None:
        fails += 1
        continue
    h, w = piece.shape[:2]
    pieces.append(piece)
    meta.append((angle, center[0], center[1], w, h))

print('extracted', len(pieces), 'fails', fails, 't', time.time()-t0)
ws = np.array([m[3] for m in meta])
hs = np.array([m[4] for m in meta])
print('width value counts:')
uw, cw = np.unique(ws, return_counts=True)
for u, c_ in zip(uw, cw):
    if c_ > 2: print(f'  w={u}: {c_}')
print('height value counts:')
uh, ch = np.unique(hs, return_counts=True)
for u, c_ in zip(uh, ch):
    if c_ > 2: print(f'  h={u}: {c_}')
print('odd big', odd[:10])
