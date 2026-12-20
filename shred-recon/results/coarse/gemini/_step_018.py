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

c480 = p480[[is_cream(p) for p in p480]] # (72, 480, 96, 3)
c312 = p312[[is_cream(p) for p in p312]] # (18, 312, 96, 3)
bg = np.array([238.0, 248.0, 255.0], dtype=np.float32)

# Check top half vs bottom half ink on c312!
for i, p in enumerate(c312):
    top_ink = (np.abs(p[2:156, 2:-2].astype(float) - bg).max(axis=-1) > 10).sum()
    bot_ink = (np.abs(p[156:-2, 2:-2].astype(float) - bg).max(axis=-1) > 10).sum()
    print(f"c312[{i:2d}]: top_ink={top_ink:5d}, bot_ink={bot_ink:5d}")
