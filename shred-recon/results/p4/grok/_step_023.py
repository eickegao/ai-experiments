import numpy as np
from PIL import Image
import cv2

img = np.array(Image.open('tray.png'))
arr16 = img.astype(np.int16)
dev = np.maximum(np.abs(arr16[:,:,0] - arr16[:,:,1] - 50), np.abs(arr16[:,:,1] - arr16[:,:,2] - 48))
mask = (dev > 10).astype(np.uint8) * 255
# light close to fill small holes in photo pieces
kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3,3))
mask_c = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
contours, _ = cv2.findContours(mask_c, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

dims = []
n_skip = 0
for c in contours:
    a = cv2.contourArea(c)
    if a < 2000:
        continue
    rect = cv2.minAreaRect(c)
    box = cv2.boxPoints(rect)
    # identify long edge direction
    d01 = np.linalg.norm(box[1]-box[0])
    d12 = np.linalg.norm(box[2]-box[1])
    if d01 >= d12:
        long_len, short_len = d01, d12
        src = np.float32([box[0], box[1], box[2], box[3]])
    else:
        long_len, short_len = d12, d01
        src = np.float32([box[1], box[2], box[3], box[0]])
    if long_len < 50 or long_len > 700:
        n_skip += 1
        continue
    dst_w = int(round(long_len))
    dst_h = int(round(short_len))
    if dst_w < 2 or dst_h < 2:
        continue
    dst = np.float32([[0,0],[dst_w-1,0],[dst_w-1,dst_h-1],[0,dst_h-1]])
    M = cv2.getPerspectiveTransform(src, dst)
    wdev = cv2.warpPerspective(dev, M, (dst_w, dst_h), flags=cv2.INTER_NEAREST, borderValue=0)
    paper = (wdev > 10).astype(np.uint8)
    # largest component
    nlab, labels, stats, _ = cv2.connectedComponentsWithStats(paper, connectivity=8)
    if nlab < 2:
        continue
    areas = stats[1:, cv2.CC_STAT_AREA]
    i = 1 + np.argmax(areas)
    pw = stats[i, cv2.CC_STAT_WIDTH]
    ph = stats[i, cv2.CC_STAT_HEIGHT]
    dims.append((max(pw,ph), min(pw,ph), a, long_len, short_len))

dims = np.array(dims)
print('n', len(dims), 'skipped', n_skip)
print('paper long percentiles', np.percentile(dims[:,0], [1,5,10,25,50,75,90,95,99]))
print('paper short percentiles', np.percentile(dims[:,1], [1,5,10,25,50,75,90,95,99]))

# histograms
print('--- paper long hist ---')
for lo in range(50, 650, 10):
    c = ((dims[:,0]>=lo)&(dims[:,0]<lo+10)).sum()
    if c:
        print(f'{lo}-{lo+10}: {c}')
print('--- paper short hist ---')
for lo in range(10, 80, 2):
    c = ((dims[:,1]>=lo)&(dims[:,1]<lo+2)).sum()
    if c:
        print(f'{lo}-{lo+2}: {c}')
