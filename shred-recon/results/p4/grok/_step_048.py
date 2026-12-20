import numpy as np
from PIL import Image
import cv2

dev = np.load('dev.npy')
img = np.array(Image.open('tray.png'))
mask = (dev > 8).astype(np.uint8) * 255
contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

def piece_geometry(contour):
    pts = contour.reshape(-1, 2).astype(np.float64)
    c = pts.mean(axis=0)
    X = pts - c
    cov = X.T @ X
    eigvals, eigvecs = np.linalg.eigh(cov)
    long_axis = eigvecs[:, 1]
    short_axis = eigvecs[:, 0]
    proj_l = X @ long_axis
    proj_s = X @ short_axis
    s_min, s_max = proj_s.min(), proj_s.max()
    band = max(2.0, (s_max - s_min) * 0.12)
    def slope_of(sel):
        el = proj_l[sel]
        es = proj_s[sel]
        order = np.argsort(el)
        el, es = el[order], es[order]
        n = len(el)
        lo, hi = int(n*0.08), int(n*0.92)
        el, es = el[lo:hi], es[lo:hi]
        if len(el) < 5:
            return 0.0
        A = np.vstack([el, np.ones(len(el))]).T
        sl, _ = np.linalg.lstsq(A, es, rcond=None)[0]
        return sl
    sl1 = slope_of(proj_s < s_min + band)
    sl2 = slope_of(proj_s > s_max - band)
    slope = (sl1 + sl2) / 2
    new_long = long_axis + slope * short_axis
    new_long /= np.linalg.norm(new_long)
    new_short = np.array([-new_long[1], new_long[0]])
    proj_l = (pts - c) @ new_long
    proj_s = (pts - c) @ new_short
    center = c + new_long * (proj_l.max()+proj_l.min())/2 + new_short * (proj_s.max()+proj_s.min())/2
    angle = np.degrees(np.arctan2(new_long[1], new_long[0]))
    return angle, center, proj_l.max()-proj_l.min(), proj_s.max()-proj_s.min()

def extract_with_dev(contour, img, dev, margin=4):
    angle, center, ll, sl = piece_geometry(contour)
    # extract a bit larger
    out_w = int(round(ll)) + 2*margin
    out_h = int(round(sl)) + 2*margin
    cx, cy = center
    M = cv2.getRotationMatrix2D((float(cx), float(cy)), float(angle), 1.0)
    M[0, 2] += out_w/2 - cx
    M[1, 2] += out_h/2 - cy
    warped = cv2.warpAffine(img, M, (out_w, out_h), flags=cv2.INTER_LINEAR, borderValue=(0,0,0))
    # also warp a dev map... easier to recompute dev
    wr = warped.astype(np.int16)
    wdev = np.maximum(np.abs(wr[:,:,0]-wr[:,:,1]-50), np.abs(wr[:,:,1]-wr[:,:,2]-48))
    return warped, wdev, angle, ll, sl

# analyze edge profile of several pieces
cands = [c for c in contours if 8000 < cv2.contourArea(c) < 16000]
# pick 5
shorts_measured = []
longs_measured = []
for i, c in enumerate(cands[::30][:12]):
    warped, wdev, angle, ll, sl = extract_with_dev(c, img, dev)
    paper = wdev > 6
    # row profile (short dim is rows if long is horizontal)
    row_frac = paper.mean(axis=1)
    col_frac = paper.mean(axis=0)
    # find bounds where frac > 0.5
    rows = np.where(row_frac > 0.5)[0]
    cols = np.where(col_frac > 0.4)[0]
    if len(rows) == 0 or len(cols) == 0:
        print(i, 'no paper', warped.shape)
        continue
    ph = rows.max() - rows.min() + 1
    pw = cols.max() - cols.min() + 1
    # which is long?
    print(f'{i}: geom {ll:.1f}x{sl:.1f} paper_bbox {max(pw,ph)}x{min(pw,ph)} rows {rows.min()}-{rows.max()} cols {cols.min()}-{cols.max()} shape {warped.shape}')
    shorts_measured.append(min(pw, ph))
    longs_measured.append(max(pw, ph))

print('short measured', shorts_measured)
print('long measured', longs_measured)
