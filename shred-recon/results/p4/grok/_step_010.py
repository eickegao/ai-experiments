import numpy as np
from PIL import Image
import cv2

img = np.array(Image.open('tray.png'))
arr = img.astype(np.int16)
rg = arr[:,:,0] - arr[:,:,1]
gb = arr[:,:,1] - arr[:,:,2]
dev = np.maximum(np.abs(rg - 50), np.abs(gb - 48))
mask = (dev > 8).astype(np.uint8) * 255
kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3,3))
mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)

contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
rects = []
for c in contours:
    a = cv2.contourArea(c)
    if a < 500:
        continue
    rect = cv2.minAreaRect(c)
    (cx, cy), (w, h), angle = rect
    if w < h:
        w, h = h, w  # w is long side
    rects.append((a, w, h, angle, cx, cy))

rects = np.array(rects)
print('n', len(rects))
print('long side percentiles', np.percentile(rects[:,1], [1,5,10,25,50,75,90,95,99]))
print('short side percentiles', np.percentile(rects[:,2], [1,5,10,25,50,75,90,95,99]))
print('long side min/max', rects[:,1].min(), rects[:,1].max())
print('short side min/max', rects[:,2].min(), rects[:,2].max())

# histogram of long sides
longs = rects[:,1]
print('long < 100', (longs<100).sum())
print('long 100-250', ((longs>=100)&(longs<250)).sum())
print('long 250-350', ((longs>=250)&(longs<350)).sum())
print('long 350-450', ((longs>=350)&(longs<450)).sum())
print('long 450-700', ((longs>=450)&(longs<700)).sum())
print('long >= 700', (longs>=700).sum())

shorts = rects[:,2]
print('short < 20', (shorts<20).sum())
print('short 20-40', ((shorts>=20)&(shorts<40)).sum())
print('short 40-60', ((shorts>=40)&(shorts<60)).sum())
print('short >= 60', (shorts>=60).sum())
