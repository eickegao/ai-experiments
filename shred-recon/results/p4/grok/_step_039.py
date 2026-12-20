import numpy as np
import cv2

dev = np.load('dev.npy')
mask = (dev > 8).astype(np.uint8) * 255
# no morph
contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
areas = np.array([cv2.contourArea(c) for c in contours])
print('n', len(areas))
print('>1500', (areas>1500).sum(), '>4000', (areas>4000).sum(), '>8000', (areas>8000).sum())
print('>20000', (areas>20000).sum())
print('area percentiles of >1500', np.percentile(areas[areas>1500], [1,5,25,50,75,95,99]))

# distance between piece centers - are any very close (merged risk)?
centers = []
rects_wh = []
for c, a in zip(contours, areas):
    if a < 4000:
        continue
    rect = cv2.minAreaRect(c)
    (cx, cy), (w, h), ang = rect
    if w < h:
        w, h = h, w
    centers.append((cx, cy))
    rects_wh.append((w, h, a))
centers = np.array(centers)
print('pieces >4000', len(centers))
# sample nearest neighbor distances
# use a subset for speed via scipy
from scipy.spatial import cKDTree
tree = cKDTree(centers)
dists, idxs = tree.query(centers, k=2)
nn = dists[:, 1]
print('nn dist percentiles', np.percentile(nn, [0, 1, 5, 10, 25, 50]))
print('nn < 40', (nn<40).sum(), 'nn<60', (nn<60).sum(), 'nn<80', (nn<80).sum())
