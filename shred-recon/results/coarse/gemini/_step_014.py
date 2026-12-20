import numpy as np
import cv2

data = np.load("pieces.npz")
p480 = data["patches_480"]
p312 = data["patches_312"]

def is_cream(p):
    interior = p[2:-2, 2:-2]
    m = (np.abs(interior[:,:,0].astype(int) - 238) <= 3) & \
        (np.abs(interior[:,:,1].astype(int) - 248) <= 3) & \
        (np.abs(interior[:,:,2].astype(int) - 255) <= 3)
    return m.mean() > 0.2

cream480 = np.array([is_cream(p) for p in p480])
cream312 = np.array([is_cream(p) for p in p312])

# Check blankness in cream vs white!
def check_blank(patches, bg_color):
    n_ totally_blank = 0
    edge_nonblank = []
    for p in patches:
        interior = p[1:-1, 1:-1].astype(int)
        diff = np.abs(interior - bg_color).max(axis=2)
        non_bg = (diff > 5).sum()
        if non_bg == 0:
            n_totally_blank += 1
        # Check left edge (col 1..2), right edge (col -3..-2), top (row 1..2), bot (row -3..-2)
        l = (np.abs(p[1:-1, 1:3].astype(int) - bg_color).max(axis=2) > 5).sum()
        r = (np.abs(p[1:-1, -3:-1].astype(int) - bg_color).max(axis=2) > 5).sum()
        t = (np.abs(p[1:3, 1:-1].astype(int) - bg_color).max(axis=2) > 5).sum()
        b = (np.abs(p[-3:-1, 1:-1].astype(int) - bg_color).max(axis=2) > 5).sum()
        edge_nonblank.append((non_bg, l, r, t, b))
    return n_totally_blank, np.array(edge_nonblank)

# Wait: fix variable name typo before running
