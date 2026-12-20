import numpy as np
from PIL import Image
import cv2

img = np.array(Image.open('tray.png'))
arr16 = img.astype(np.int16)
dev = np.maximum(np.abs(arr16[:,:,0] - arr16[:,:,1] - 50), np.abs(arr16[:,:,1] - arr16[:,:,2] - 48))
mask = (dev > 10).astype(np.uint8) * 255
kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3,3))
mask_c = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
contours, _ = cv2.findContours(mask_c, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

areas = []
for c in contours:
    areas.append(cv2.contourArea(c))
areas = np.array(areas)
print('total contours', len(areas))
print('area < 500', (areas<500).sum())
print('500-2000', ((areas>=500)&(areas<2000)).sum())
print('2000-8000', ((areas>=2000)&(areas<8000)).sum())
print('8000-16000', ((areas>=8000)&(areas<16000)).sum())
print('16000-30000', ((areas>=16000)&(areas<30000)).sum())
print('>30000', (areas>=30000).sum())
print('large areas', np.sort(areas[areas>16000])[:40])
print('small areas 500-8000', np.sort(areas[(areas>=500)&(areas<8000)])[:30])
