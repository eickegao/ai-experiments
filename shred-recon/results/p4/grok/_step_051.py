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
    eigvals, eigvecs = np.linalg.eigh(X.T @ X)
    long_axis = eigvecs[:, 1]
    short_axis = eigvecs[:, 0]
    proj_l = X @ long_axis
    proj_s = X @ short_axis
    s_min, s_max = proj_s.min(), proj_s.max()
    band = max(2.0, (s_max - s_min) * 0.12)
    def slope_of(sel):
        el = proj_l[sel]; es = proj_s[sel]
        order = np.argsort(el)
        el, es = el[order], es[order]
        n = len(el); lo, hi = max(0,int(n*0.08)), int(n*0.92)
        if hi-lo < 5: return 0.0
        el, es = el[lo:hi], es[lo:hi]
        A = np.vstack([el, np.ones(len(el))]).T
        sl, _ = np.linalg.lstsq(A, es, rcond=None)[0]
        return sl
    slope = (slope_of(proj_s < s_min + band) + slope_of(proj_s > s_max - band)) / 2
    new_long = long_axis + slope * short_axis
    new_long /= np.linalg.norm(new_long)
    new_short = np.array([-new_long[1], new_long[0]])
    proj_l = (pts - c) @ new_long
    proj_s = (pts - c) @ new_short
    center = c + new_long*((proj_l.max()+proj_l.min())/2) + new_short*((proj_s.max()+proj_s.min())/2)
    angle = np.degrees(np.arctan2(new_long[1], new_long[0]))
    return angle, center, proj_l.max()-proj_l.min(), proj_s.max()-proj_s.min()

def rot_extract(contour, pad=6):
    angle, center, ll, sl = piece_geometry(contour)
    out_w = int(np.ceil(ll)) + 2*pad
    out_h = int(np.ceil(sl)) + 2*pad
    cx, cy = float(center[0]), float(center[1])
    M = cv2.getRotationMatrix2D((cx, cy), angle, 1.0)
    M[0, 2] += out_w/2 - cx
    M[1, 2] += out_h/2 - cy
    warped = cv2.warpAffine(img, M, (out_w, out_h), flags=cv2.INTER_LINEAR, borderValue=(180,130,80))
    return warped, angle, ll, sl

def find_edges_by_gradient(warped):
    gray = warped.astype(np.float32).mean(axis=2)
    # gradient along short axis (rows)
    gy = np.abs(np.diff(gray, axis=0))
    # average over middle 80% of columns to avoid ends
    c0, c1 = int(gray.shape[1]*0.15), int(gray.shape[1]*0.85)
    prof = gy[:, c0:c1].mean(axis=1)
    return prof, gray

# test several pieces of different types
cands = [c for c in contours if 8000 < cv2.contourArea(c) < 16000]
# sample diverse by position
shown = 0
profiles = []
for i, c in enumerate(cands):
    if i % 97 != 0:
        continue
    warped, angle, ll, sl = rot_extract(c)
    prof, gray = find_edges_by_gradient(warped)
    # top peaks
    peaks = np.argsort(prof)[-6:][::-1]
    print(f'--- piece {i} shape {warped.shape} ll {ll:.1f} sl {sl:.1f}')
    print('top grad peaks (row, val):', [(int(p), round(float(prof[p]),1)) for p in peaks])
    # also print mean gray per row
    rowgray = gray.mean(axis=1)
    print('row gray:', ' '.join(f'{g:.0f}' for g in rowgray))
    shown += 1
    if shown >= 6:
        break
