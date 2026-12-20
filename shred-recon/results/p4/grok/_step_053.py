import numpy as np
from PIL import Image
import cv2, time

t0 = time.time()
dev = np.load('dev.npy')
img = np.array(Image.open('tray.png'))
mask = (dev > 8).astype(np.uint8) * 255
contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
cands = [c for c in contours if cv2.contourArea(c) > 3000]
print('cands', len(cands), 't', time.time()-t0)

def piece_geometry(contour):
    pts = contour.reshape(-1, 2).astype(np.float64)
    c = pts.mean(axis=0)
    X = pts - c
    eigvals, eigvecs = np.linalg.eigh(X.T @ X)
    long_axis = eigvecs[:, np.argmax(eigvals)]
    short_axis = np.array([-long_axis[1], long_axis[0]])
    proj_l = X @ long_axis
    proj_s = X @ short_axis
    s_min, s_max = proj_s.min(), proj_s.max()
    band = max(2.5, (s_max - s_min) * 0.18)
    def slope_of(sel):
        el = proj_l[sel]; es = proj_s[sel]
        if el.size < 8:
            return 0.0
        order = np.argsort(el)
        el, es = el[order], es[order]
        n = len(el)
        lo, hi = int(n*0.1), int(n*0.9)
        el, es = el[lo:hi], es[lo:hi]
        # trim outliers in es
        med = np.median(es)
        keep = np.abs(es - med) < 4
        el, es = el[keep], es[keep]
        if el.size < 8:
            return 0.0
        sl = np.linalg.lstsq(np.vstack([el, np.ones(len(el))]).T, es, rcond=None)[0][0]
        return sl
    slope = 0.5 * (slope_of(proj_s <= s_min + band) + slope_of(proj_s >= s_max - band))
    new_long = long_axis + slope * short_axis
    new_long /= np.linalg.norm(new_long)
    new_short = np.array([-new_long[1], new_long[0]])
    # ensure short axis points roughly... doesn't matter
    proj_l = (pts - c) @ new_long
    proj_s = (pts - c) @ new_short
    center = c + new_long * ((proj_l.max()+proj_l.min())/2) + new_short * ((proj_s.max()+proj_s.min())/2)
    angle = np.degrees(np.arctan2(new_long[1], new_long[0]))
    return angle, center, float(proj_l.max()-proj_l.min()), float(proj_s.max()-proj_s.min())

def extract_piece(contour):
    angle, center, ll, sl = piece_geometry(contour)
    pad = 8
    out_w = int(np.ceil(ll)) + 2*pad
    out_h = int(np.ceil(sl)) + 2*pad
    # guard huge (merged)
    if out_w > 800 or out_h > 200:
        return None
    cx, cy = float(center[0]), float(center[1])
    M = cv2.getRotationMatrix2D((cx, cy), angle, 1.0)
    M[0, 2] += out_w/2 - cx
    M[1, 2] += out_h/2 - cy
    warped = cv2.warpAffine(img, M, (out_w, out_h), flags=cv2.INTER_LINEAR,
                            borderMode=cv2.BORDER_CONSTANT, borderValue=(180, 130, 80))
    gray = warped.astype(np.float32).mean(axis=2)
    # short-axis gradient (along rows), average over central columns
    gy = np.abs(np.diff(gray, axis=0))
    c0 = int(out_w * 0.2); c1 = int(out_w * 0.8)
    if c1 <= c0 + 5:
        return None
    prof_s = gy[:, c0:c1].mean(axis=1)
    # find best pair of peaks separated by 24-36 px (or smaller for edge pieces)
    # use a simple approach: smooth slightly, find peaks
    # candidate rows with high gradient
    # We'll search for the pair with sep closest to 32 and high combined strength
    n = len(prof_s)
    # take top candidates
    if n < 20:
        return None
    # threshold
    thr = max(8.0, np.percentile(prof_s, 90))
    cand_rows = np.where(prof_s >= thr)[0]
    # non-max suppression
    peaks = []
    for r in np.argsort(prof_s)[::-1]:
        if prof_s[r] < 8:
            break
        if all(abs(r - p) > 3 for p in peaks):
            peaks.append(int(r))
        if len(peaks) >= 8:
            break
    best = None
    for i in range(len(peaks)):
        for j in range(i+1, len(peaks)):
            a, b = peaks[i], peaks[j]
            if a > b:
                a, b = b, a
            sep = b - a
            if 20 <= sep <= 40:
                score = prof_s[a] + prof_s[b] - abs(sep - 32) * 2
                if best is None or score > best[0]:
                    best = (score, a, b, sep)
    if best is None:
        # try wider search for narrow edge pieces
        for i in range(len(peaks)):
            for j in range(i+1, len(peaks)):
                a, b = peaks[i], peaks[j]
                if a > b: a, b = b, a
                sep = b - a
                if 6 <= sep <= 40:
                    score = prof_s[a] + prof_s[b] - abs(sep - 32) * 1.5
                    if best is None or score > best[0]:
                        best = (score, a, b, sep)
    if best is None:
        return None
    _, r0, r1, sep = best
    # paper rows are r0+1 .. r1 inclusive
    top = r0 + 1
    bot = r1  # inclusive
    if bot - top + 1 < 6:
        return None
    # long-axis edges: gradient along columns, averaged over paper rows
    gx = np.abs(np.diff(gray, axis=1))
    paper_rows = gray[top:bot+1]
    # use rows slightly inset
    inset = 2 if (bot-top) > 8 else 0
    prof_l = gx[top+inset:bot+1-inset].mean(axis=0) if bot-top > 6 else gx[top:bot+1].mean(axis=0)
    # find peaks near the ends (within first/last 25 px) with high gradient, or the strongest near each end
    # expected length 320 or 312, the piece geom ll is approximate
    # search for left edge in first 30 cols and right edge in last 30, but the paper might not fill the canvas
    # better: find the two peaks with separation 280-340 or whatever the content is
    peaks_l = []
    for r in np.argsort(prof_l)[::-1]:
        if prof_l[r] < 6:
            break
        if all(abs(int(r) - p) > 3 for p in peaks_l):
            peaks_l.append(int(r))
        if len(peaks_l) >= 10:
            break
    best_l = None
    for i in range(len(peaks_l)):
        for j in range(i+1, len(peaks_l)):
            a, b = peaks_l[i], peaks_l[j]
            if a > b: a, b = b, a
            sep_l = b - a
            if 40 <= sep_l <= 340:
                # prefer sep near 320 or 312
                pen = min(abs(sep_l - 320), abs(sep_l - 312), abs(sep_l - 280)) 
                # actually just prefer larger seps that are near expected, with high grad
                score = prof_l[a] + prof_l[b] - pen * 0.5
                # bonus if close to 320 or 312
                if abs(sep_l - 320) <= 4 or abs(sep_l - 312) <= 4:
                    score += 30
                if best_l is None or score > best_l[0]:
                    best_l = (score, a, b, sep_l)
    if best_l is None:
        return None
    _, c_left, c_right, sep_l = best_l
    left = c_left + 1
    right = c_right  # inclusive
    piece = warped[top:bot+1, left:right+1]
    return piece, angle, piece.shape[1], piece.shape[0]  # width (long), height (short)

# test on 30 pieces
ok = 0
sizes = []
fails = 0
examples = []
for i, c in enumerate(cands[:40]):
    res = extract_piece(c)
    if res is None:
        fails += 1
        continue
    piece, angle, w, h = res
    sizes.append((w, h))
    ok += 1
    if len(examples) < 8:
        examples.append(piece)

print('ok', ok, 'fails', fails, 'of', 40)
print('sizes', sizes[:20])
print('t', time.time()-t0)

# save examples scaled
thumbs = []
for p in examples:
    th = cv2.resize(p, (160, max(8, int(160*p.shape[0]/p.shape[1]))))
    # pad to height 20
    if th.shape[0] < 20:
        th = cv2.copyMakeBorder(th, 0, 20-th.shape[0], 0, 0, cv2.BORDER_CONSTANT, value=(180,130,80))
    thumbs.append(th[:20])
if thumbs:
    Image.fromarray(np.vstack(thumbs)).save('extract_test.png')
    print('saved test', np.vstack(thumbs).shape)
