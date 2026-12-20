import numpy as np
from PIL import Image
import cv2

dev = np.load('dev.npy')
img = np.array(Image.open('tray.png'))
mask = (dev > 8).astype(np.uint8) * 255
contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

large = []
for c in contours:
    a = cv2.contourArea(c)
    if a > 20000:
        large.append(c)
print('large', len(large))

# draw each large contour's bbox region
for i, c in enumerate(large):
    x, y, w, h = cv2.boundingRect(c)
    pad = 20
    x0, y0 = max(0, x-pad), max(0, y-pad)
    x1, y1 = min(img.shape[1], x+w+pad), min(img.shape[0], y+h+pad)
    crop = img[y0:y1, x0:x1].copy()
    # scale down if big
    scale = 400 / max(crop.shape[:2])
    if scale < 1:
        crop = cv2.resize(crop, (int(crop.shape[1]*scale), int(crop.shape[0]*scale)))
    Image.fromarray(crop).save(f'large_{i}.png')
    print(i, 'bbox', w, h, 'area', cv2.contourArea(c))
