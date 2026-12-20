import numpy as np
from PIL import Image
import cv2

img = np.array(Image.open('tray.png'))
dev = np.load('dev.npy')
mask = (dev > 8).astype(np.uint8)
contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
cands = [c for c in contours if 8000 < cv2.contourArea(c) < 16000]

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
    return angle, center, float(pl.max()-pl.min()), float(ps.max()-ps.min()), pl, ps, pts, new_long, new_short, c

# extract one piece fully and save zoomed strips of both ends and middle
c = cands[10]
angle, center, ll, sl, pl, ps, pts, nl, ns, cc = geometry(c)
print('ll', ll, 'sl', sl, 'angle', angle)
pad = 14
out_w = int(np.ceil(ll))+2*pad
out_h = int(np.ceil(sl))+2*pad
cx, cy = float(center[0]), float(center[1])
M = cv2.getRotationMatrix2D((cx, cy), angle, 1.0)
M[0,2] += out_w/2 - cx
M[1,2] += out_h/2 - cy
warped = cv2.warpAffine(img, M, (out_w, out_h), flags=cv2.INTER_LINEAR, borderValue=(180,130,80))
print('warped', warped.shape)
# save with short axis x3
vis = np.repeat(warped, 3, axis=0)
Image.fromarray(vis).save('debug_piece.png')
# column mean gray
gray = warped.mean(2)
print('col gray every 5:', ' '.join(f'{gray[:,i].mean():.0f}' for i in range(0, warped.shape[1], 8)))
