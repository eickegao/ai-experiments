import cv2
import numpy as np

img = cv2.imread("tray.png")
B = img[:,:,0].astype(np.float32)
G = img[:,:,1].astype(np.float32)
R = img[:,:,2].astype(np.float32)

d1 = G - B
d2 = R - G
alpha = (d1 + d2) / 98.0
line_err = np.abs(50.0 * d1 - 48.0 * d2) / 69.3108938
B_norm = B / np.maximum(alpha, 0.1)

wood_or_shadow = (line_err < 1.6) & (alpha > 0.55) & (alpha < 1.02) & (B_norm > 25.0) & (B_norm < 150.0)
piece_mask = (~wood_or_shadow).astype(np.uint8)

num_cc, labels, stats, centroids = cv2.connectedComponentsWithStats(piece_mask, connectivity=8)

# Inspect all CCs with area >= 20
rects = []
for i in range(1, num_cc):
    area = stats[i, cv2.CC_STAT_AREA]
    if area < 20:
        continue
    x0 = stats[i, cv2.CC_STAT_LEFT]
    y0 = stats[i, cv2.CC_STAT_TOP]
    w0 = stats[i, cv2.CC_STAT_WIDTH]
    h0 = stats[i, cv2.CC_STAT_HEIGHT]
    sub = (labels[y0:y0+h0, x0:x0+w0] == i).astype(np.uint8)
    cnts, _ = cv2.findContours(sub, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    pts = np.vstack(cnts)
    pts[:, 0, 0] += x0
    pts[:, 0, 1] += y0
    (cx, cy), (rw, rh), ang = cv2.minAreaRect(pts)
    short_s, long_s = min(rw, rh), max(rw, rh)
    rects.append((i, area, cx, cy, short_s, long_s, rw, rh, ang))

print(f"Total CCs with area >= 20: {len(rects)}")
# Histogram of (round(short_s), round(long_s)) for long_s > 290
full_rects = [r for r in rects if r[5] > 295 and r[4] > 28]
partial_rects = [r for r in rects if not (r[5] > 295 and r[4] > 28)]
print(f"Full rects (long>295, short>28): {len(full_rects)}")
print(f"Partial rects: {len(partial_rects)}")

from collections import Counter
size_counts = Counter((int(round(r[4])), int(round(r[5]))) for r in full_rects)
print("Full rect rounded sizes:", size_counts.most_common(20))

print("\nPartial rects details (sorted by area desc):")
for r in sorted(partial_rects, key=lambda x: -x[1])[:50]:
    print(f"  id={r[0]:4d} area={r[1]:5d} center=({r[2]:6.1f},{r[3]:6.1f}) size=({r[4]:5.1f} x {r[5]:5.1f})")
