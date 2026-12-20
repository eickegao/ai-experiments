import numpy as np
from PIL import Image
import cv2

dev = np.load('dev.npy')
img = np.array(Image.open('tray.png'))
mask = (dev > 8).astype(np.uint8) * 255
contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

def piece_angle_and_size(contour):
    """Fit long-axis angle precisely from contour edges. Returns angle (deg, long axis vs x), center, long_len, short_len."""
    pts = contour.reshape(-1, 2).astype(np.float64)
    # PCA for initial angle
    c = pts.mean(axis=0)
    X = pts - c
    cov = X.T @ X
    eigvals, eigvecs = np.linalg.eigh(cov)
    long_axis = eigvecs[:, 1]  # largest eigenvalue
    short_axis = eigvecs[:, 0]
    # orient long axis
    proj_l = X @ long_axis
    proj_s = X @ short_axis
    # edge points: those near the extremes of short projection (the two long edges)
    s_min, s_max = proj_s.min(), proj_s.max()
    s_range = s_max - s_min
    band = max(2.0, s_range * 0.15)
    edge1 = pts[proj_s < s_min + band]
    edge2 = pts[proj_s > s_max - band]
    def fit_angle(edge_pts, axis):
        # project onto long axis, fit short-projection vs long-projection
        el = (edge_pts - c) @ long_axis
        es = (edge_pts - c) @ short_axis
        if len(el) < 5:
            return 0.0
        # robust: use middle 80% 
        order = np.argsort(el)
        el, es = el[order], es[order]
        n = len(el)
        lo, hi = int(n*0.05), int(n*0.95)
        el, es = el[lo:hi], es[lo:hi]
        if len(el) < 5:
            return 0.0
        A = np.vstack([el, np.ones(len(el))]).T
        slope, intercept = np.linalg.lstsq(A, es, rcond=None)[0]
        return slope  # des/del in the axis frame; angle correction ~ atan(slope)
    slope1 = fit_angle(edge1, long_axis)
    slope2 = fit_angle(edge2, long_axis)
    slope = (slope1 + slope2) / 2
    # correct long axis by the slope
    # new long axis = normalize(long_axis + slope * short_axis)
    new_long = long_axis + slope * short_axis
    new_long = new_long / np.linalg.norm(new_long)
    new_short = np.array([-new_long[1], new_long[0]])
    # recompute projections with corrected axes
    proj_l = (pts - c) @ new_long
    proj_s = (pts - c) @ new_short
    # use percentiles to trim AA halo (outer 1-2 px)
    # The true paper edge is inside the halo. We'll measure full extent first.
    long_len = proj_l.max() - proj_l.min()
    short_len = proj_s.max() - proj_s.min()
    # center as midpoint of projections
    center = c + new_long * (proj_l.max() + proj_l.min()) / 2 + new_short * (proj_s.max() + proj_s.min()) / 2
    angle = np.degrees(np.arctan2(new_long[1], new_long[0]))
    return angle, center, long_len, short_len, new_long, new_short

# test on a few contours and extract
def extract(contour, img, inset=1.5):
    angle, center, long_len, short_len, new_long, new_short = piece_angle_and_size(contour)
    # output size: trim inset from each side
    out_w = int(round(long_len - 2*inset))
    out_h = int(round(short_len - 2*inset))
    out_w = max(out_w, 4)
    out_h = max(out_h, 4)
    # map output pixels to source
    # output (x along long, y along short), centered
    # use warpAffine
    # source center, rotation so long axis becomes horizontal (x)
    # angle is long axis vs x-axis. To make long axis horizontal, rotate by -angle
    cx, cy = center
    M = cv2.getRotationMatrix2D((cx, cy), angle, 1.0)
    # after rotation, piece is horizontal, centered at (cx, cy) but the output canvas
    # We want to extract a window of size out_w x out_h centered on the rotated center
    # Adjust translation so center maps to (out_w/2, out_h/2)
    # getRotationMatrix2D maps (cx,cy) to (cx,cy). We want it at (out_w/2, out_h/2)
    M[0, 2] += out_w/2 - cx
    M[1, 2] += out_h/2 - cy
    warped = cv2.warpAffine(img, M, (out_w, out_h), flags=cv2.INTER_LINEAR, borderValue=(200, 150, 100))
    return warped, angle, long_len, short_len

# extract 8 random pieces and one we know, save a sheet
rng = np.random.default_rng(0)
cands = [c for c in contours if cv2.contourArea(c) > 8000]
idxs = rng.choice(len(cands), size=16, replace=False)
thumbs = []
for i in idxs:
    warped, angle, ll, sl = extract(cands[i], img)
    print(f'piece long={ll:.1f} short={sl:.1f} angle={angle:.2f} out={warped.shape}')
    # make thumb: height 24, width proportional but cap
    th = cv2.resize(warped, (200, 24))
    thumbs.append(th)
sheet = np.vstack(thumbs)
Image.fromarray(sheet).save('sheet.png')
print('saved sheet', sheet.shape)
