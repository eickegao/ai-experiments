import cv2
import numpy as np

img = cv2.imread("tray.png").astype(np.float32)
H, W, C = img.shape

# Look at top 50 rows across x: at what x does the border darkening happen?
top_prof_x = img[:50, :, :].mean(axis=(0, 2))
for x in [0, 25, 50, 100, 150, 200, 300, 500, 1000, 2000, 3900]:
    print(f"x={x:4d}: {top_prof_x[x]:.2f}")
