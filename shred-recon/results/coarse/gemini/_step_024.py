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

c480 = p480[[is_cream(p) for p in p480]]
c312 = p312[[is_cream(p) for p in p312]]
bg = np.array([238.0, 248.0, 255.0], dtype=np.float32)

def detect_ruled_ys(p):
    m = (np.abs(p[:, 2:-2, 0].astype(int) - 232) <= 4) & \
        (np.abs(p[:, 2:-2, 1].astype(int) - 216) <= 4) & \
        (np.abs(p[:, 2:-2, 2].astype(int) - 205) <= 4)
    counts = m.sum(axis=1)
    pair_counts = counts[:-1] + counts[1:]
    ys = []
    y = 1
    while y < len(pair_counts) - 1:
        if pair_counts[y] >= 12 and pair_counts[y] >= pair_counts[y-1] and pair_counts[y] >= pair_counts[y+1]:
            ys.append(y + 0.5)
            y += 10
        else:
            y += 1
    return ys

targets_480 = {
    (0, 0): 56.5, (0, 1): 70.5,
    (1, 0): 16.5, (1, 1): 22.5,
    (2, 0): 64.5, (2, 1): 62.5,
    (3, 0): 24.5, (3, 1): 14.5,
}

rows_patches = {0: [], 1: [], 2: [], 3: [], 4: []}
blanks_480 = []
blanks_312 = []

for p in c480:
    if (np.abs(p[2:-2, 2:-2].astype(float) - bg).max(axis=-1) > 8).sum() == 0:
        blanks_480.append(p)
    else:
        ys = detect_ruled_ys(p)
        med_mod = np.median([y % 88 for y in ys])
        r, rot = min(targets_480.keys(), key=lambda k: abs(med_mod - targets_480[k]))
        rows_patches[r].append(p if rot == 0 else p[::-1, ::-1])

for p in c312:
    if (np.abs(p[2:-2, 2:-2].astype(float) - bg).max(axis=-1) > 8).sum() == 0:
        blanks_312.append(p)
    else:
        ys = detect_ruled_ys(p)
        rows_patches[4].append(p if abs(ys[0] - 72.5) < 2.0 else p[::-1, ::-1])

# Check left and right blue-ruled-line termination in each row!
for r in range(5):
    ps = rows_patches[r]
    left_ruled = []
    right_ruled = []
    for k, p in enumerate(ps):
        ml = (np.abs(p[:, 1:4, 0].astype(int) - 232) <= 5) & (np.abs(p[:, 1:4, 2].astype(int) - 205) <= 5)
        mr = (np.abs(p[:, 92:95, 0].astype(int) - 232) <= 5) & (np.abs(p[:, 92:95, 2].astype(int) - 205) <= 5)
        left_ruled.append(ml.sum())
        right_ruled.append(mr.sum())
    print(f"Row {r}: zero left_ruled={[k for k,v in enumerate(left_ruled) if v==0]}, zero right_ruled={[k for k,v in enumerate(right_ruled) if v==0]}")
