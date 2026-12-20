import numpy as np
from PIL import Image
import cv2

img = np.array(Image.open('tray.png'))
arr = img.astype(np.int16)
dev = np.maximum(np.abs(arr[:,:,0] - arr[:,:,1] - 50), np.abs(arr[:,:,1] - arr[:,:,2] - 48))
# stricter mask for interior
mask = (dev > 15).astype(np.uint8) * 255
contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

angles = []
for c in contours:
    a = cv2.contourArea(c)
    if a < 4000 or a > 18000:
        continue
    rect = cv2.minAreaRect(c)
    (cx, cy), (w, h), angle = rect
    angles.append(angle)  # opencv angle is [-90, 0)

angles = np.array(angles)
print('n', len(angles), 'min', angles.min(), 'max', angles.max())
# check if angles are multiples of something
# opencv minAreaRect angle is in [-90, 0]
print('sample angles', np.sort(angles)[:30])
print('...')
# fractional parts
frac = np.abs(angles) % 1
print('frac mean', frac.mean(), 'std', frac.std())
# check uniqueness
print('unique rounded to 0.1', len(np.unique(np.round(angles, 1))))
print('unique rounded to 1', len(np.unique(np.round(angles, 0))))
