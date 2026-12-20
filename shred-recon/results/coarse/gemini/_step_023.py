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

# Check blue ruled line phases for all 72 c480 and 18 c312 pieces!
# How to detect exact blue ruled line y-profile even when covered partially by dark ink?
# Notice: dark blue/purple handwriting ink has BGR ~ [167, 148, 165] (all channels < 200),
# whereas clean light-blue ruled line has BGR == [232, 216, 205] (B in [226, 236], G in [210, 222], R in [199, 211])!
# Even simpler: count pixels in each row y that match BGR == [232, 216, 205] within +-4!
def detect_ruled_ys(p):
    m = (np.abs(p[:, 2:-2, 0].astype(int) - 232) <= 4) & \
        (np.abs(p[:, 2:-2, 1].astype(int) - 216) <= 4) & \
        (np.abs(p[:, 2:-2, 2].astype(int) - 205) <= 4)
    counts = m.sum(axis=1) # (H,)
    # Find peaks where pairs of rows (y, y+1) have high counts!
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

# Classify all c480 pieces!
# Expected upright mod88: row0->56.5, row1->16.5, row2->64.5, row3->24.5
# Expected flipped mod88: row0->70.5, row1->22.5, row2->62.5, row3->14.5
targets_480 = {
    (0, 0): 56.5, (0, 1): 70.5,
    (1, 0): 16.5, (1, 1): 22.5,
    (2, 0): 64.5, (2, 1): 62.5,
    (3, 0): 24.5, (3, 1): 14.5,
}

rows_480 = {0: [], 1: [], 2: [], 3: []}
blanks_480 = []
unclassified_480 = []

for i, p in enumerate(c480):
    non_bg = (np.abs(p[2:-2, 2:-2].astype(float) - bg).max(axis=-1) > 8).sum()
    if non_bg == 0:
        blanks_480.append(p)
        continue
    ys = detect_ruled_ys(p)
    if len(ys) == 0:
        unclassified_480.append((i, p))
        continue
    med_mod = np.median([y % 88 for y in ys])
    best_key = min(targets_480.keys(), key=lambda k: abs(med_mod - targets_480[k]))
    err = abs(med_mod - targets_480[best_key])
    if err > 0.6:
        print(f"WARNING piece {i}: med_mod={med_mod}, err={err}, ys={ys}")
    r, rot = best_key
    p_up = p if rot == 0 else p[::-1, ::-1]
    rows_480[r].append((i, p_up))

print("Classified 480 per row:", {r: len(rows_480[r]) for r in range(4)}, "blanks:", len(blanks_480), "unclassified:", len(unclassified_480))

# Classify c312 pieces!
# Upright ruled line at y = 72.5, flipped at 311 - 72.5 = 238.5!
row_312 = []
blanks_312 = []
unclassified_312 = []
for i, p in enumerate(c312):
    non_bg = (np.abs(p[2:-2, 2:-2].astype(float) - bg).max(axis=-1) > 8).sum()
    if non_bg == 0:
        blanks_312.append(p)
        continue
    ys = detect_ruled_ys(p)
    if len(ys) > 0:
        y0 = ys[0]
        if abs(y0 - 72.5) < 2.0:
            row_312.append((i, p))
        elif abs(y0 - 238.5) < 2.0:
            row_312.append((i, p[::-1, ::-1]))
        else:
            unclassified_312.append((i, p, ys))
    else:
        unclassified_312.append((i, p, ys))

print("Classified 312:", len(row_312), "blanks:", len(blanks_312), "unclassified:", len(unclassified_312))
