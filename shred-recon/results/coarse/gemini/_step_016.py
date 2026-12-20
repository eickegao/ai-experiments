import numpy as np
import cv2
from scipy.ndimage import gaussian_filter1d
from scipy.optimize import linear_sum_assignment

data = np.load("pieces.npz")
p480 = data["patches_480"]
p312 = data["patches_312"]

def is_cream(p):
    interior = p[2:-2, 2:-2]
    m = (np.abs(interior[:,:,0].astype(int) - 238) <= 3) & \
        (np.abs(interior[:,:,1].astype(int) - 248) <= 3) & \
        (np.abs(interior[:,:,2].astype(int) - 255) <= 3)
    return m.mean() > 0.2

c480 = p480[[is_cream(p) for p in p480]] # (72, 480, 96, 3)
c312 = p312[[is_cream(p) for p in p312]] # (18, 312, 96, 3)

# Let's check what colors of ink exist on the cream page!
bg = np.array([238.0, 248.0, 255.0])
diffs = np.abs(c480[:, 2:-2, 2:-2, :].astype(float) - bg)
ink_pixels = c480[:, 2:-2, 2:-2, :][diffs.max(axis=-1) > 15]
print("Cream ink pixel count:", len(ink_pixels), "median BGR:", np.median(ink_pixels, axis=0))

# Notice also: on col 0 and col 95, wood tray is DARKER than [238,248,255], specifically BGR ~ [75, 125, 175]
# Can we check col 0 and col 95 on blank cream pieces to see exact border profile?
blank_c = [p for p in c480 if (np.abs(p[2:-2, 2:-2].astype(float) - bg).max(axis=-1) > 8).sum() == 0]
print("Blank cream 480 count:", len(blank_c))
for col in [0, 1, 2, 93, 94, 95]:
    vals = np.array([p[10:-10, col] for p in blank_c])
    print(f" col {col}: mean={vals.mean(axis=(0,1)).round(1)}, min={vals.min(axis=(0,1))}, max={vals.max(axis=(0,1))}")
