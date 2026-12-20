import cv2
import numpy as np

img = cv2.imread("tray.png")
b, g, r = img[:,:,0].astype(np.int16), img[:,:,1].astype(np.int16), img[:,:,2].astype(np.int16)
gb = g - b
rg = r - g
wood_or_shadow = (gb >= 28) & (gb <= 50) & (rg >= 30) & (rg <= 52) & (np.abs(50 * gb - 48 * rg) <= 110)
fg = (~wood_or_shadow).astype(np.uint8) * 255
fg_clean = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (7, 7)))
fg_clean = cv2.morphologyEx(fg_clean, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5)))

num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(fg_clean)

n_312 = 0
n_480 = 0
outliers = []
for i in range(1, num_labels):
    x, y, w, h, area = stats[i]
    sub_mask = (labels[y:y+h, x:x+w] == i).astype(np.uint8)
    contours, _ = cv2.findContours(sub_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cnt = max(contours, key=cv2.contourArea)
    (cx, cy), (rw, rh), angle = cv2.minAreaRect(cnt)
    s, l = min(rw, rh), max(rw, rh)
    if abs(l - 312) < 15:
        n_312 += 1
        target_l = 312
    else:
        n_480 += 1
        target_l = 480
    if abs(s - 96) > 0.4 or abs(l - target_l) > 0.4:
        outliers.append((i, s, l, target_l, area, x, y, w, h))

print(f"n_312={n_312}, n_480={n_480}, outliers={len(outliers)}")
for o in outliers:
    print(" outlier:", o)
