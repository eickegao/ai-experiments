import numpy as np
from PIL import Image
import cv2, os, json

img = np.array(Image.open('tray.png'))
H, W = img.shape[:2]
print('loaded', img.shape)

r = img[:,:,0].astype(np.int16)
g = img[:,:,1].astype(np.int16)
b = img[:,:,2].astype(np.int16)
dev = np.maximum(np.abs(r - g - 50), np.abs(g - b - 48)).astype(np.uint8)
# save dev for later? it's 61MB, ok
np.save('dev.npy', dev)
print('dev saved', dev.max())

mask = (dev > 3).astype(np.uint8) * 255
# close small holes but don't merge pieces. pieces are separated by gaps.
# check typical gap... use small kernel
kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
print('mask ready', mask.mean())

contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
print('contours', len(contours))

# filter
good = []
for c in contours:
    a = cv2.contourArea(c)
    if a < 1500:
        continue
    good.append(c)
print('good', len(good))
print('done prep')
