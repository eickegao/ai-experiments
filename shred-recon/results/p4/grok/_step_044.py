import numpy as np
from PIL import Image
import cv2

dev = np.load('dev.npy')
mask = (dev > 8).astype(np.uint8) * 255
contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
large = [c for c in contours if cv2.contourArea(c) > 20000]
c = large[5]
x, y, w, h = cv2.boundingRect(c)
roi = mask[y:y+h, x:x+w].copy()
# draw contour filled
filled = np.zeros_like(roi)
cv2.drawContours(filled, [c - [x, y]], -1, 255, -1)
Image.fromarray(filled).save('large5_mask.png')
print(filled.shape, filled.mean())
# erode and see components
k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5,5))
er = cv2.erode(filled, k, iterations=2)
n, labels = cv2.connectedComponents(er)
print('components after erode', n-1)
