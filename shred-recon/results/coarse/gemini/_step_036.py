import numpy as np
import cv2
from scipy.ndimage import gaussian_filter1d

data = np.load("pieces.npz")
p480 = data["patches_480"]
p312 = data["patches_312"]

def is_cream(p):
    interior = p[2:-2, 2:-2]
    m = (np.abs(interior[:,:,0].astype(int) - 238) <= 3) & \
        (np.abs(interior[:,:,1].astype(int) - 248) <= 3) & \
        (np.abs(interior[:,:,2].astype(int) - 255) <= 3)
    return m.mean() > 0.2

w480 = p480[[not is_cream(p) for p in p480]]
w312 = p312[[not is_cream(p) for p in p312]]

doodle_colors = np.array([
    [10, 214, 255], [3, 183, 255], [143, 157, 42], [236, 56, 131],
    [83, 70, 38], [70, 57, 230], [255, 134, 58], [7, 86, 251], [97, 162, 244]
])
invoice_exact = np.array([
    [121, 78, 31], [245, 238, 232]
])

def split_pools(patches):
    doodle_idx, inv_idx, photo_idx, gray_idx, blank_idx = [], [], [], [], []
    for i, p in enumerate(patches):
        sub = p[2:-2, 2:-2].astype(int)
        nw_mask = (255 - sub).max(axis=2) > 4
        if nw_mask.sum() == 0:
            blank_idx.append(i)
            continue
        pix = sub[nw_mask]
        d_m = (np.abs(pix[:, None, :] - doodle_colors[None, :, :]).max(axis=2) <= 2).any(axis=1).sum()
        i_m = (np.abs(pix[:, None, :] - invoice_exact[None, :, :]).max(axis=2) <= 2).any(axis=1).sum()
        gray_frac = ((np.abs(pix[:,0] - pix[:,1]) <= 3) & (np.abs(pix[:,1] - pix[:,2]) <= 3)).mean()
        if d_m >= 20:
            doodle_idx.append(i)
        elif i_m >= 15:
            inv_idx.append(i)
        elif gray_frac < 0.75:
            photo_idx.append(i)
        else:
            gray_idx.append(i)
    return doodle_idx, inv_idx, photo_idx, gray_idx, blank_idx

d4, i4, ph4, g4, b4 = split_pools(w480)
d3, i3, ph3, g3, b3 = split_pools(w312)

# Check non-white fill fraction of g4 pieces (to see if 1 piece is dense photo vs 26 sparse invoice text, or maybe photo is 15x4=60 minus top white margin!)
print("g4 fill fractions sorted descending:")
g4_fills = []
for idx in g4:
    sub = w480[idx, 2:-2, 2:-2].astype(int)
    fill = ((255 - sub).max(axis=2) > 4).mean()
    g4_fills.append((fill, idx))
g4_fills.sort(reverse=True)
print([(round(f, 3), idx) for f, idx in g4_fills[:10]])

# Also check minimum fill fraction among ph4 (the 59 photo pieces)!
ph4_fills = []
for idx in ph4:
    sub = w480[idx, 2:-2, 2:-2].astype(int)
    fill = ((255 - sub).max(axis=2) > 4).mean()
    ph4_fills.append((fill, idx))
ph4_fills.sort()
print("ph4 smallest 10 fill fractions:", [(round(f, 3), idx) for f, idx in ph4_fills[:10]])
