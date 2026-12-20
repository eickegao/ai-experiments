import numpy as np
from PIL import Image
import cv2

dev = np.load('dev.npy')
img = np.array(Image.open('tray.png'))
mask = (dev > 8).astype(np.uint8) * 255
contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

# reuse geometry - import by redefining briefly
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
        n = len(el); lo, hi = int(n*0.08), int(n*0.92)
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

# find a mostly white piece
cands = [c for c in contours if 9000 < cv2.contourArea(c) < 14000]
for c in cands[50:80]:
    angle, center, ll, sl = piece_geometry(c)
    out_w = int(round(ll)) + 8
    out_h = int(round(sl)) + 8
    cx, cy = center
    M = cv2.getRotationMatrix2D((float(cx), float(cy)), float(angle), 1.0)
    M[0, 2] += out_w/2 - cx
    M[1, 2] += out_h/2 - cy
    warped = cv2.warpAffine(img, M, (out_w, out_h), flags=cv2.INTER_LINEAR, borderValue=(0,0,0))
    # check if mostly white
    white_frac = ((warped[:,:,0]>240)&(warped[:,:,1]>240)&(warped[:,:,2]>240)).mean()
    if white_frac > 0.4:
        print('found white piece', warped.shape, 'white', white_frac, 'll', ll, 'sl', sl)
        # print middle column cross-section (all rows)
        mid = warped.shape[1]//2
        print('cross section at col', mid)
        for i in range(warped.shape[0]):
            print(i, warped[i, mid].tolist(), 'gray', int(warped[i, mid].mean()))
        # save x3
        Image.fromarray(np.repeat(warped, 4, axis=0)).save('white_piece.png')
        break
