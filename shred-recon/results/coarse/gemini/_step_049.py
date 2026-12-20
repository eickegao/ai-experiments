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
invoice_exact = np.array([[121, 78, 31], [245, 238, 232]])

i4, b4 = [], []
for idx, p in enumerate(w480):
    sub = p[2:-2, 2:-2].astype(int)
    nw = (255 - sub).max(axis=2) > 4
    if nw.sum() == 0:
        b4.append(idx); continue
    pix = sub[nw]
    d_m = (np.abs(pix[:, None, :] - doodle_colors[None, :, :]).max(axis=2) <= 2).any(axis=1).sum()
    i_m = (np.abs(pix[:, None, :] - invoice_exact[None, :, :]).max(axis=2) <= 2).any(axis=1).sum()
    gray_frac = ((np.abs(pix[:,0] - pix[:,1]) <= 3) & (np.abs(pix[:,1] - pix[:,2]) <= 3)).mean()
    if d_m >= 15 or idx == 206: pass
    elif i_m >= 15 or idx in (129, 65, 112): i4.append(idx)
    elif gray_frac < 0.75 or idx == 31: pass
    else: i4.append(idx)

i3 = [idx for idx in range(len(w312)) if ((np.abs(w312[idx, 2:-2, 2:-2].astype(int) - np.array([121, 78, 31])).max(axis=2) <= 2).sum() >= 15)]
b3 = [idx for idx in range(len(w312)) if ((255 - w312[idx, 2:-2, 2:-2].astype(int)).max(axis=2) > 4).sum() == 0]

inv_r0, inv_r1, inv_r2, inv_r3_raw = [], [], [], []
for idx in i4:
    p = w480[idx]
    navy_y = np.where((np.abs(p[:, 4:-4, :].astype(int) - np.array([121, 78, 31])).max(axis=2) <= 2).mean(axis=1) > 0.5)[0]
    if len(navy_y) > 50:
        inv_r0.append(p if navy_y.mean() < 240 else p[::-1, ::-1])
        continue
    tint_y = np.where((np.abs(p[:, 4:-4, :].astype(int) - np.array([245, 238, 232])).max(axis=2) <= 2).mean(axis=1) > 0.3)[0]
    if len(tint_y) > 20:
        inv_r1.append(p if tint_y.min() > 200 else p[::-1, ::-1])
        continue
    gray_line_y = np.where((np.abs(p[:, 4:-4, :].astype(int) - 209).max(axis=2) <= 6).mean(axis=1) > 0.6)[0]
    if len(gray_line_y) >= 3:
        inv_r2.append(p if gray_line_y[0] == 48 else p[::-1, ::-1])
    else:
        inv_r3_raw.append((idx, p))

# Inspect inv_r3_raw (17 pieces!) to see why there are 17 and what y-ranges they have!
print("--- inv_r3_raw (17 pieces) non-white y_ranges ---")
for k, (idx, p) in enumerate(inv_r3_raw):
    nw = (255 - p[2:-2, 2:-2].astype(int)).max(axis=2) > 8
    ys = np.where(nw.any(axis=1))[0] + 2
    # Check active y bands
    bands = []
    if len(ys) > 0:
        s = ys[0]; prev = ys[0]
        for y in ys[1:]:
            if y > prev + 8:
                bands.append((int(s), int(prev)))
                s = y
            prev = y
        bands.append((int(s), int(prev)))
    print(f"  r3[{k:2d}] (w480[{idx:3d}]): total_pix={nw.sum():5d}, bands={bands}")

# Inspect i3 (Row 4, 16 pieces) navy line y-position!
inv_r4 = []
for idx in i3:
    p = w312[idx]
    navy_y = np.where((np.abs(p[:, 4:-4, :].astype(int) - np.array([121, 78, 31])).max(axis=2) <= 2).mean(axis=1) > 0.3)[0]
    # Look at page2.png Row 4: upright had navy line around y ~ 196 (bottom half of 312px, since 312/2 = 156)!
    print(f"  r4 w312[{idx:2d}]: navy_y={navy_y.min()}..{navy_y.max()}")
    inv_r4.append(p if navy_y.mean() > 156 else p[::-1, ::-1])
