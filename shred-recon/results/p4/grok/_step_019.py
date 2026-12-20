import numpy as np
from PIL import Image
import cv2

img = np.array(Image.open('tray.png'))
arr16 = img.astype(np.int16)
dev = np.maximum(np.abs(arr16[:,:,0] - arr16[:,:,1] - 50), np.abs(arr16[:,:,1] - arr16[:,:,2] - 48))
mask = (dev > 12).astype(np.uint8) * 255
contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

# find a mostly-white piece with some content, extract at full res
best = None
for c in contours:
    a = cv2.contourArea(c)
    if 9000 < a < 13000:
        best = c
        break

rect = cv2.minAreaRect(best)
box = cv2.boxPoints(rect)
d01 = np.linalg.norm(box[1]-box[0])
d12 = np.linalg.norm(box[2]-box[1])
print('rect', rect, 'd01', d01, 'd12', d12)

# expand the box slightly and warp to a larger canvas so we can see edges
if d01 >= d12:
    p0, p1, p2, p3 = box[0], box[1], box[2], box[3]
    long_len, short_len = d01, d12
else:
    p0, p1, p2, p3 = box[1], box[2], box[3], box[0]
    long_len, short_len = d12, d01

# expand source quad outward by 8 px
def expand_quad(pts, margin):
    pts = pts.astype(np.float32)
    c = pts.mean(axis=0)
    out = []
    for p in pts:
        v = p - c
        v = v / (np.linalg.norm(v) + 1e-6)
        # this expands radially, not perpendicular. OK for inspection
        out.append(p + v * margin * 1.5)
    return np.float32(out)

src = np.float32([p0, p1, p2, p3])
src_exp = expand_quad(src, 15)
dst_w = int(round(long_len)) + 30
dst_h = int(round(short_len)) + 30
dst = np.float32([[15, 15], [dst_w-16, 15], [dst_w-16, dst_h-16], [15, dst_h-16]])
M = cv2.getPerspectiveTransform(src_exp, dst)
warped = cv2.warpPerspective(img, M, (dst_w, dst_h), flags=cv2.INTER_NEAREST)
Image.fromarray(warped).save('piece_full.png')
print('saved', warped.shape)

# also print a column profile of "is paper" across the short dimension
arrw = warped.astype(np.int16)
devw = np.maximum(np.abs(arrw[:,:,0]-arrw[:,:,1]-50), np.abs(arrw[:,:,1]-arrw[:,:,2]-48))
paper = devw > 8
# average across long dimension
col_frac = paper.mean(axis=1)  # for each row (short dimension)
print('row paper fraction:')
for i, f in enumerate(col_frac):
    print(f'{i:3d}: {f:.2f}')
