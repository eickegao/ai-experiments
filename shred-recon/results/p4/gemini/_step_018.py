import cv2
import numpy as np

img = cv2.imread("tray.png")
B = img[:,:,0].astype(np.float32)
G = img[:,:,1].astype(np.float32)
R = img[:,:,2].astype(np.float32)

d1 = G - B
d2 = R - G
alpha = (d1 + d2) / 98.0
line_err = np.abs(50.0 * d1 - 48.0 * d2) / 69.3108938 # hypot(50,48)
B_norm = B / np.maximum(alpha, 0.1)

wood_or_shadow = (line_err < 1.6) & (alpha > 0.55) & (alpha < 1.02) & (B_norm > 25.0) & (B_norm < 150.0)
piece_mask = (~wood_or_shadow).astype(np.uint8)

# Check margins (outer 50px all around) for ANY false positives!
fp_top = piece_mask[:50, :].sum()
fp_bot = piece_mask[-50:, :].sum()
fp_left = piece_mask[:, :50].sum()
fp_right = piece_mask[:, -50:].sum()
print("Margin false positives (top, bot, left, right):", fp_top, fp_bot, fp_left, fp_right)

# Morphological closing with small kernel (e.g. 5x5) just to bridge tiny 1-2px gaps inside brown photo pieces?
# Wait: first check raw connected components WITHOUT closing, and WITH 3x3 / 5x5 closing, to be careful not to merge two nearby pieces!
num_raw, labels_raw, stats_raw, _ = cv2.connectedComponentsWithStats(piece_mask, connectivity=8)
areas_raw = stats_raw[1:, cv2.CC_STAT_AREA]
print("Raw CCs total:", len(areas_raw))
print("Raw CCs with area > 500:", (areas_raw > 500).sum())
print("Raw CCs with area in [50, 500]:", ((areas_raw >= 50) & (areas_raw <= 500)).sum())
print("Raw CCs with area < 50:", (areas_raw < 50).sum())
print("Quantiles of area (>500):", np.quantile(areas_raw[areas_raw > 500], [0.0, 0.01, 0.05, 0.5, 0.95, 0.99, 1.0]))
print("Sorted smallest 30 areas (>50):", np.sort(areas_raw[areas_raw >= 50])[:30])
print("Sorted largest 20 areas:", np.sort(areas_raw)[-20:])
