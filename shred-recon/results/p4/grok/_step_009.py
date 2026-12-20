import numpy as np
from PIL import Image
import cv2

img = np.array(Image.open('tray.png'))
print(img.shape, img.dtype)
arr = img.astype(np.int16)
rg = arr[:,:,0] - arr[:,:,1]
gb = arr[:,:,1] - arr[:,:,2]
dev = np.maximum(np.abs(rg - 50), np.abs(gb - 48))
# paper if deviation > 8 (allow some AA)
mask = (dev > 8).astype(np.uint8) * 255
print('mask fraction', mask.mean()/255)
# morphological close then open to clean
kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5,5))
mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
print('mask fraction after morph', mask.mean()/255)

# find contours
contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
print('num contours', len(contours))
areas = np.array([cv2.contourArea(c) for c in contours])
print('area percentiles', np.percentile(areas, [0,1,5,10,25,50,75,90,95,99,100]))
print('areas > 500', (areas>500).sum(), 'areas > 2000', (areas>2000).sum(), 'areas > 5000', (areas>5000).sum())
# expected piece area: 32*320 = 10240, edge pieces smaller
print('areas between 1000 and 15000', ((areas>1000)&(areas<15000)).sum())
print('areas > 15000', (areas>15000).sum())
