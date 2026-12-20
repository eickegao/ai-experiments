import numpy as np
from PIL import Image
import cv2

img = np.array(Image.open('tray.png'))
arr = img.astype(np.int16)
rg = arr[:,:,0] - arr[:,:,1]
gb = arr[:,:,1] - arr[:,:,2]
dev = np.maximum(np.abs(rg - 50), np.abs(gb - 48))
mask = (dev > 6).astype(np.uint8) * 255
# no morph to get cleaner sizes
contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

shorts = []
longs = []
for c in contours:
    a = cv2.contourArea(c)
    if a < 2000:
        continue
    rect = cv2.minAreaRect(c)
    (cx, cy), (w, h), angle = rect
    if w < h:
        w, h = h, w
    longs.append(w)
    shorts.append(h)

shorts = np.array(shorts)
longs = np.array(longs)
print('n', len(shorts))
# histogram short
bins = np.arange(20, 80, 1)
hist, edges = np.histogram(shorts, bins=bins)
for i, h in enumerate(hist):
    if h > 5:
        print(f'short {edges[i]:.0f}-{edges[i+1]:.0f}: {h}')

print('--- long ---')
bins = np.arange(280, 400, 2)
hist, edges = np.histogram(longs, bins=bins)
for i, h in enumerate(hist):
    if h > 5:
        print(f'long {edges[i]:.0f}-{edges[i+1]:.0f}: {h}')
