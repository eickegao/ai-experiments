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
        return float(np.polyfit(el, es, 1)[0])
    sl = 0.5*(slope(ps <= s0+band) + slope(ps >= s1-band))
    new_long = long_axis + sl*short_axis
    new_long /= np.linalg.norm(new_long)
    new_short = np.array([-new_long[1], new_long[0]])
    pl = (pts-c) @ new_long
    ps = (pts-c) @ new_short
    center = c + new_long*((pl.max()+pl.min())/2) + new_short*((ps.max()+ps.min())/2)
    angle = float(np.degrees(np.arctan2(new_long[1], new_long[0])))
    return angle, center, float(pl.max()-pl.min()), float(ps.max()-ps.min())

def warp_piece(center, angle, ll, sl, pad=12):
    out_w = int(np.ceil(ll)) + 2*pad
    out_h = int(np.ceil(sl)) + 2*pad
    cx, cy = float(center[0]), float(center[1])
    M = cv2.getRotationMatrix2D((cx, cy), angle, 1.0)
    M[0,2] += out_w/2 - cx
    M[1,2] += out_h/2 - cy
    warped = cv2.warpAffine(img, M, (out_w, out_h), flags=cv2.INTER_LINEAR,
                            borderMode=cv2.BORDER_CONSTANT, borderValue=(180,130,80))
    return warped

def find_width_edges(gray):
    """Return top, bot inclusive paper rows. Short axis is rows."""
    H, W = gray.shape
    gy = np.abs(np.diff(gray.astype(np.float32), axis=0))
    c0, c1 = int(W*0.25), int(W*0.75)
    prof = gy[:, c0:c1].mean(1)
    # peaks
    peaks = []
    for r in np.argsort(prof)[::-1]:
        if prof[r] < 6: break
        if all(abs(int(r)-p) > 3 for p in peaks):
            peaks.append(int(r))
        if len(peaks) >= 8: break
    best = None
    for i in range(len(peaks)):
        for j in range(i+1, len(peaks)):
            a, b = sorted((peaks[i], peaks[j]))
            sep = b - a
            if 26 <= sep <= 38:
                score = float(prof[a]+prof[b]) - abs(sep-32)*3
                if best is None or score > best[0]:
                    best = (score, a, b)
    if best is None:
        return None
    _, r0, r1 = best
    return r0+1, r1  # inclusive

def find_length_edges(gray, top, bot):
    """Long axis is columns. Search near expected ends."""
    H, W = gray.shape
    gx = np.abs(np.diff(gray.astype(np.float32), axis=1))
    ins = 3
    if bot - top < 12:
        ins = 1
    prof = gx[top+ins:bot+1-ins].mean(0)
    # center of canvas
    mid = W / 2
    # left window: columns where a 320 or 312 piece's left edge would be
    # piece half-length 160 or 156, edge gradient is at the outside of the paper
    # search a generous window
    def best_in_window(lo, hi):
        lo = max(0, int(lo)); hi = min(len(prof)-1, int(hi))
        if hi <= lo: return None
        seg = prof[lo:hi+1]
        k = int(np.argmax(seg))
        return lo+k, float(seg[k])
    # try both target lengths and pick stronger consistent pair
    best = None
    for half in (160, 156, 152, 148):
        # left edge near mid-half, right edge near mid+half
        # the gradient index is the boundary just outside paper, so paper left = peak+1, and
        # distance between peaks ≈ length
        lp, ls = best_in_window(mid - half - 12, mid - half + 12) or (None, None)
        rp, rs = best_in_window(mid + half - 12, mid + half + 12) or (None, None)
        if lp is None or rp is None: continue
        sep = rp - lp
        if not (40 < sep < 340): continue
        score = ls + rs - abs(sep - 2*half)*0.5
        if best is None or score > best[0]:
            best = (score, lp, rp, sep)
    if best is None:
        # fallback: strongest peak in left third and right third
        left_end = int(W*0.25)
        right_start = int(W*0.75)
        lp = int(np.argmax(prof[:left_end]))
        rp = right_start + int(np.argmax(prof[right_start:]))
        if prof[lp] > 8 and prof[rp] > 8:
            best = (prof[lp]+prof[rp], lp, rp, rp-lp)
    if best is None:
        return None
    _, lp, rp, sep = best
    return lp+1, rp  # inclusive paper cols

pieces_raw = []
metas = []
fails = 0
for c in cands:
    angle, center, ll, sl = geometry(c)
    if ll > 420 or sl > 70:
        fails += 1
        continue
    warped = warp_piece(center, angle, max(ll, 300), max(sl, 30))
    gray = warped.mean(2)
    we = find_width_edges(gray)
    if we is None:
        fails += 1
        continue
    top, bot = we
    le = find_length_edges(gray, top, bot)
    if le is None:
        fails += 1
        continue
    left, right = le
    piece = warped[top:bot+1, left:right+1].copy()
    pieces_raw.append(piece)
    metas.append((angle, float(center[0]), float(center[1]), piece.shape[1], piece.shape[0]))

print('extracted', len(pieces_raw), 'fails', fails, 't', round(time.time()-t0, 2))
ws = np.array([m[3] for m in metas])
hs = np.array([m[4] for m in metas])
print('W counts (long):')
for u, c_ in zip(*np.unique(ws, return_counts=True)):
    if c_ >= 3:
        print(f'  {u}: {c_}')
print('H counts (short):')
for u, c_ in zip(*np.unique(hs, return_counts=True)):
    if c_ >= 2:
        print(f'  {u}: {c_}')
print('W min/max', ws.min(), ws.max(), 'H min/max', hs.min(), hs.max())
