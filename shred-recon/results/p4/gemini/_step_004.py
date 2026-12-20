import cv2
import numpy as np

img = cv2.imread("tray.png")
H, W, C = img.shape

# Check margins (first 100 cols, last 100 cols)
left_margin = img[:, :80, :].astype(np.float32)
right_margin = img[:, -80:, :].astype(np.float32)
top_margin = img[:80, :, :].astype(np.float32)
bot_margin = img[-80:, :, :].astype(np.float32)

print("Left vs Right margin diff std:", np.std(left_margin.mean(axis=1) - right_margin.mean(axis=1)))
print("Left margin horizontal std (across 80 px):", np.mean(np.std(left_margin, axis=1)))
print("Top margin horizontal std (across all W):", np.mean(np.std(top_margin, axis=1)))

# Estimate wood profile per row y from left and right 80px
row_bg = 0.5 * (np.median(img[:, :80, :], axis=1) + np.median(img[:, -80:, :], axis=1))
diff = img.astype(np.float32) - row_bg[:, None, :]
abs_diff = np.max(np.abs(diff), axis=2)
l2_diff = np.linalg.norm(diff, axis=2)

print("Top margin l2_diff quantiles (50, 90, 99, max):", np.quantile(l2_diff[:80, :], [0.5, 0.9, 0.99, 1.0]))
print("Bot margin l2_diff quantiles (50, 90, 99, max):", np.quantile(l2_diff[-80:, :], [0.5, 0.9, 0.99, 1.0]))

# Save a visualization of diff on the crop [500:1500, 500:1500]
crop_diff = diff[500:1500, 500:1500]
# Look at signed brightness diff (piece vs shadow vs wood)
signed_lum = np.mean(crop_diff, axis=2)
vis = np.clip(signed_lum * 2 + 128, 0, 255).astype(np.uint8)
cv2.imwrite("crop_signed_diff.png", vis)
cv2.imwrite("crop_l2_diff.png", np.clip(l2_diff[500:1500, 500:1500] * 2, 0, 255).astype(np.uint8))
