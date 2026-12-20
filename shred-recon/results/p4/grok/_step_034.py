import numpy as np
from PIL import Image
import cv2

img = np.array(Image.open('frag1.png'))
r, g, b = img[:,:,0].astype(int), img[:,:,1].astype(int), img[:,:,2].astype(int)
dev = np.maximum(np.abs(r-g-50), np.abs(g-b-48))
for thr in [0, 1, 2, 3]:
    mask = (dev > thr).astype(np.uint8)*255
    Image.fromarray(mask).save(f'mask_thr{thr}.png')
print('saved')
# also check shadow: is shadow exactly wood?
# from the zoom image, shadow is darker brown
print('dev value counts', np.bincount(dev.ravel(), minlength=5)[:8])
