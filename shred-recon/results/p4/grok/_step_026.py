import numpy as np
from PIL import Image
import cv2

img = np.array(Image.open('tray.png'))
H, W = img.shape[:2]
arr16 = img.astype(np.int16)
dev = np.maximum(np.abs(arr16[:,:,0] - arr16[:,:,1] - 50), np.abs(arr16[:,:,1] - arr16[:,:,2] - 48))
mask = (dev > 10).astype(np.uint8) * 255
kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3,3))
mask_c = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
contours, _ = cv2.findContours(mask_c, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

print('image', W, H)
small_info = []
for c in contours:
    a = cv2.contourArea(c)
    if a < 400 or a > 8000:
        continue
    rect = cv2.minAreaRect(c)
    (cx, cy), (w, h), ang = rect
    if w < h:
        w, h = h, w
    # distance to image border
    box = cv2.boxPoints(rect)
    minx, miny = box.min(axis=0)
    maxx, maxy = box.max(axis=0)
    border_dist = min(minx, miny, W-1-maxx, H-1-maxy)
    small_info.append((a, w, h, cx, cy, border_dist))

small_info = sorted(small_info, key=lambda t: t[0])
print('n small', len(small_info))
for s in small_info:
    print(f'area={s[0]:7.0f} long={s[1]:6.1f} short={s[2]:5.1f} pos=({s[3]:6.0f},{s[4]:6.0f}) border_dist={s[5]:.0f}')
