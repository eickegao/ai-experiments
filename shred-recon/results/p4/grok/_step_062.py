import numpy as np
from PIL import Image
import cv2, time

t0 = time.time()
img = np.array(Image.open('tray.png'))
dev_img = np.load('dev.npy')
mask = (dev_img > 8).astype(np.uint8)
contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
cands = [c for c in contours if cv2.contourArea(c) > 2500]
print('cands', len(cands), flush=True)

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
    band = max(2.5, (s1 - s0) * 0.18)
    def slope(sel):
        el, es = pl[sel], ps[sel]
        if el.size < 8:
            return 0.0
        o = np.argsort(el)
        el, es = el[o], es[o]
        n = len(el)
        lo, hi = int(n * 0.1), int(n * 0.9)
        el, es = el[lo:hi], es[lo:hi]
        med = np.median(es)
        k = np.abs(es - med) < 4
        el, es = el[k], es[k]
        if el.size < 8:
            return 0.0
        return float(np.polyfit(el, es, 1)[0])
    sl = 0.5 * (slope(ps <= s0 + band) + slope(ps >= s1 - band))
    new_long = long_axis + sl * short_axis
    new_long /= np.linalg.norm(new_long)
    new_short = np.array([-new_long[1], new_long[0]])
    pl = (pts - c) @ new_long
    ps = (pts - c) @ new_short
    center = c + new_long * ((pl.max() + pl.min()) / 2) + new_short * ((ps.max() + ps.min()) / 2)
    angle = float(np.degrees(np.arctan2(new_long[1], new_long[0])))
    return angle, center, float(pl.max() - pl.min()), float(ps.max() - ps.min())

pieces = []  # list of (L, W, 3) page-oriented (long vertical)
centers = []
angles = []
fails = 0

for c in cands:
    angle, center, ll, sl = geometry(c)
    if ll > 420 or sl > 70:
        fails += 1
        continue
    pad = 12
    # make canvas big enough
    canvas_l = int(max(ll, 340)) + 2 * pad
    canvas_s = int(max(sl, 50)) + 2 * pad
    cx, cy = float(center[0]), float(center[1])
    M = cv2.getRotationMatrix2D((cx, cy), angle, 1.0)
    M[0, 2] += canvas_l / 2 - cx
    M[1, 2] += canvas_s / 2 - cy
    warped = cv2.warpAffine(img, M, (canvas_l, canvas_s), flags=cv2.INTER_LINEAR,
                            borderMode=cv2.BORDER_CONSTANT, borderValue=(180, 130, 80))
    gray = warped.astype(np.float32).mean(2)
    # short-axis edges via gradient
    gy = np.abs(np.diff(gray, axis=0))
    c0, c1 = int(canvas_l * 0.3), int(canvas_l * 0.7)
    prof = gy[:, c0:c1].mean(1)
    peaks = []
    for r in np.argsort(prof)[::-1]:
        if prof[r] < 6:
            break
        if all(abs(int(r) - p) > 3 for p in peaks):
            peaks.append(int(r))
        if len(peaks) >= 8:
            break
    best = None
    for i in range(len(peaks)):
        for j in range(i + 1, len(peaks)):
            a, b = sorted((peaks[i], peaks[j]))
            sep = b - a
            if 26 <= sep <= 38:
                score = float(prof[a] + prof[b]) - abs(sep - 32) * 4
                if best is None or score > best[0]:
                    best = (score, a, b)
    if best is None:
        fails += 1
        continue
    _, r0, r1 = best
    top, bot = r0 + 1, r1  # inclusive, should be 32
    # long-axis via dev within paper rows, slightly inset
    ins = 2
    band = warped[top + ins:bot + 1 - ins]
    if band.shape[0] < 4:
        fails += 1
        continue
    br = band[:, :, 0].astype(np.int16)
    bg = band[:, :, 1].astype(np.int16)
    bb = band[:, :, 2].astype(np.int16)
    bdev = np.maximum(np.abs(br - bg - 50), np.abs(bg - bb - 48))
    col_frac = (bdev > 18).mean(0)
    paper_cols = np.where(col_frac > 0.55)[0]
    if paper_cols.size < 40:
        fails += 1
        continue
    # take the largest contiguous run
    breaks = np.where(np.diff(paper_cols) > 1)[0]
    starts = np.concatenate([[0], breaks + 1])
    ends = np.concatenate([breaks, [len(paper_cols) - 1]])
    run_lens = ends - starts + 1  # in index space, not quite pixel len
    # pixel length
    best_run = np.argmax(paper_cols[ends] - paper_cols[starts])
    left = int(paper_cols[starts[best_run]])
    right = int(paper_cols[ends[best_run]])
    horiz = warped[top:bot + 1, left:right + 1]
    # page orientation: long axis vertical. transpose
    page_p = np.transpose(horiz, (1, 0, 2))  # (L, W, 3)
    pieces.append(page_p)
    centers.append((cx, cy))
    angles.append(angle)

print('extracted', len(pieces), 'fails', fails, 't', round(time.time()-t0, 2), flush=True)
lengths = np.array([p.shape[0] for p in pieces])
widths = np.array([p.shape[1] for p in pieces])
print('length counts:')
for u, c_ in zip(*np.unique(lengths, return_counts=True)):
    if c_ >= 3:
        print(f'  L={u}: {c_}')
print('width counts:')
for u, c_ in zip(*np.unique(widths, return_counts=True)):
    if c_ >= 2:
        print(f'  W={u}: {c_}')

# snap near-standard sizes and stack
std_pieces = []
std_len = []
std_idx = []
for i, p in enumerate(pieces):
    L, W = p.shape[:2]
    # snap width to 32
    if 30 <= W <= 34:
        if W > 32:
            p = p[:, :32]
        elif W < 32:
            p = np.pad(p, ((0, 0), (0, 32 - W), (0, 0)), constant_values=255)
        W = 32
    else:
        continue
    # snap length
    if 318 <= L <= 322:
        target = 320
    elif 310 <= L <= 314:
        target = 312
    else:
        continue
    if L > target:
        # center crop
        off = (L - target) // 2
        p = p[off:off + target]
    elif L < target:
        p = np.pad(p, ((0, target - L), (0, 0), (0, 0)), constant_values=255)
    std_pieces.append(p)
    std_len.append(target)
    std_idx.append(i)

print('standardized', len(std_pieces), flush=True)
# save as two arrays
p320 = [p for p, L in zip(std_pieces, std_len) if L == 320]
p312 = [p for p, L in zip(std_pieces, std_len) if L == 312]
print('n320', len(p320), 'n312', len(p312))
arr320 = np.stack(p320) if p320 else np.zeros((0, 320, 32, 3), np.uint8)
arr312 = np.stack(p312) if p312 else np.zeros((0, 312, 32, 3), np.uint8)
np.savez_compressed('pieces.npz', p320=arr320, p312=arr312)
print('saved', arr320.shape, arr312.shape, 't', round(time.time()-t0, 2))
