import numpy as np
from PIL import Image
import cv2

img = np.array(Image.open('tray.png'))
arr16 = img.astype(np.int16)
dev = np.maximum(np.abs(arr16[:,:,0] - arr16[:,:,1] - 50), np.abs(arr16[:,:,1] - arr16[:,:,2] - 48))
mask = (dev > 12).astype(np.uint8) * 255
contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

# pick a few well-sized pieces at different angles and measure true width after rotation
samples = []
for c in contours:
    a = cv2.contourArea(c)
    if a < 8000 or a > 14000:
        continue
    rect = cv2.minAreaRect(c)
    (cx, cy), (w, h), angle = rect
    if w < h:
        w, h = h, w
    if 310 < w < 340 and 30 < h < 50:
        samples.append((c, cx, cy, w, h, angle))
    if len(samples) > 200:
        break

print('samples', len(samples))

def measure_piece(cx, cy, angle, img, dev):
    # rotate so long axis is horizontal
    # opencv angle: the angle is of the edge... let's use the rect properly
    pass

# Use cv2.boxPoints and warp
widths = []
heights = []
for c, cx, cy, w, h, angle in samples[:80]:
    rect = cv2.minAreaRect(c)
    box = cv2.boxPoints(rect)
    # get width/height and angle from rect
    (rcx, rcy), (rw, rh), rang = rect
    # make rw the long side
    if rw < rh:
        rw, rh = rh, rw
        rang = rang + 90
    # extract rotated crop
    M = cv2.getRotationMatrix2D((rcx, rcy), rang, 1.0)
    # determine crop size
    pad = 10
    # warp a region
    # simpler: warp the whole local window
    x0 = int(rcx - rw/2 - 20)
    y0 = int(rcy - rw/2 - 20)
    x1 = int(rcx + rw/2 + 20)
    y1 = int(rcy + rw/2 + 20)
    x0 = max(0, x0); y0 = max(0, y0)
    x1 = min(img.shape[1], x1); y1 = min(img.shape[0], y1)
    local = img[y0:y1, x0:x1]
    local_dev = dev[y0:y1, x0:x1]
    lcx, lcy = rcx - x0, rcy - y0
    M = cv2.getRotationMatrix2D((lcx, lcy), rang, 1.0)
    rot = cv2.warpAffine(local, M, (local.shape[1], local.shape[0]), flags=cv2.INTER_LINEAR, borderValue=(0,0,0))
    rot_dev = cv2.warpAffine(local_dev, M, (local.shape[1], local.shape[0]), flags=cv2.INTER_NEAREST, borderValue=0)
    paper = rot_dev > 12
    # center region
    cy_i, cx_i = int(lcy), int(lcx)
    # measure width (vertical extent since long axis is horizontal after rotation? )
    # rang was set so long side is... need to verify orientation
    # Let's just look at the bounding box of paper near center
    ys, xs = np.where(paper)
    if len(xs) < 100:
        continue
    # The piece should be a thin rectangle. Measure both extents.
    # Use central 50% to avoid end caps
    # First find principal bounds
    bw = xs.max() - xs.min() + 1
    bh = ys.max() - ys.min() + 1
    widths.append(min(bw, bh))
    heights.append(max(bw, bh))

print('measured short: mean', np.mean(widths), 'std', np.std(widths), 'min', np.min(widths), 'max', np.max(widths))
print('percentiles short', np.percentile(widths, [5,25,50,75,95]))
print('measured long: mean', np.mean(heights), 'std', np.std(heights))
print('percentiles long', np.percentile(heights, [5,25,50,75,95]))
