import cv2
import numpy as np

img = cv2.imread("tray.png")
b, g, r = img[:,:,0].astype(np.int16), img[:,:,1].astype(np.int16), img[:,:,2].astype(np.int16)

# Wood + shadow detector
gb = g - b
rg = r - g
wood_or_shadow = (gb >= 28) & (gb <= 50) & (rg >= 30) & (rg <= 52) & (np.abs(50 * gb - 48 * rg) <= 110)

fg = (~wood_or_shadow).astype(np.uint8) * 255

# Morphological close with small kernel (e.g. 5x5) in case any photo pixels match wood color, then open (3x3)
kernel_close = cv2.getStructuringElement(cv2.MORPH_RECT, (7, 7))
kernel_open = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
fg_clean = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, kernel_close)
fg_clean = cv2.morphologyEx(fg_clean, cv2.MORPH_OPEN, kernel_open)

# Save crop1 mask check
cv2.imwrite("crop_fg_clean.png", fg_clean[100:800, 1400:2600])

num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(fg_clean)
print("Total raw components (excluding bg):", num_labels - 1)

areas = stats[1:, cv2.CC_STAT_AREA]
print("Areas sorted (first 20 smallest):", np.sort(areas)[:20])
print("Count with area > 2000:", np.sum(areas > 2000))

# For each component > 2000, fit minAreaRect!
rects = []
for i in range(1, num_labels):
    if stats[i, cv2.CC_STAT_AREA] < 2000:
        continue
    x, y, w, h, area = stats[i]
    sub_mask = (labels[y:y+h, x:x+w] == i).astype(np.uint8)
    contours, _ = cv2.findContours(sub_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cnt = max(contours, key=cv2.contourArea)
    (cx, cy), (rw, rh), angle = cv2.minAreaRect(cnt)
    short_side = min(rw, rh)
    long_side = max(rw, rh)
    fill_ratio = area / (rw * rh + 1e-6)
    rects.append((short_side, long_side, area, fill_ratio, cx+x, cy+y))

rects = np.array(rects)
print("Valid rects:", len(rects))
print("short_side percentiles:", np.percentile(rects[:,0], [0, 1, 5, 25, 50, 75, 95, 99, 100]))
print("long_side percentiles:", np.percentile(rects[:,1], [0, 1, 5, 25, 50, 75, 95, 99, 100]))
print("fill_ratio min/median/max:", rects[:,3].min(), np.median(rects[:,3]), rects[:,3].max())
