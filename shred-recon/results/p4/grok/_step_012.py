import numpy as np
from PIL import Image
import cv2

img = np.array(Image.open('tray.png'))
arr = img.astype(np.int16)
rg = np.abs(arr[:,:,0] - arr[:,:,1] - 50)
gb = np.abs(arr[:,:,1] - arr[:,:,2] - 48)
dev = np.maximum(rg, gb)
mask = (dev > 6).astype(np.uint8) * 255
contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

data = []
for c in contours:
    a = cv2.contourArea(c)
    if a < 3000 or a > 20000:
        continue
    rect = cv2.minAreaRect(c)
    (cx, cy), (w, h), angle = rect
    if w < h:
        w, h = h, w
        angle = angle + 90
    # normalize angle 0-180
    angle = angle % 180
    data.append((w, h, angle, a, cx, cy))

data = np.array(data)
print('n', len(data))
# bin by angle
for a0 in range(0, 180, 15):
    sel = (data[:,2] >= a0) & (data[:,2] < a0+15)
    if sel.sum() < 5:
        continue
    print(f'angle {a0:3d}-{a0+15:3d}: n={sel.sum():4d} short mean={data[sel,1].mean():.1f} std={data[sel,1].std():.1f} long mean={data[sel,0].mean():.1f}')
