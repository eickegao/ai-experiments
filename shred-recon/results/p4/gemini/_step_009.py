import cv2
import numpy as np

img = cv2.imread("tray.png").astype(np.float32)
H, W, C = img.shape

# Check outer 50px margin max/min to verify no pieces touch outer 50px
# Row profile from left & right 50px:
lr = np.concatenate([img[:, :50, :], img[:, -50:, :]], axis=1)
row_prof = np.mean(lr, axis=1) # (H, 3)

# Horizontal vignette from top & bottom 50px after subtracting row_prof:
tb = np.concatenate([img[:50, :, :] - row_prof[:50, None, :],
                     img[-50:, :, :] - row_prof[-50:, None, :]], axis=0)
col_offset = cv2.GaussianBlur(np.mean(tb, axis=0)[None, :, :], (0, 0), 100)[0] # (W, 3)
# Center col_offset so left/right 50px mean is 0
col_offset -= 0.5 * (col_offset[:50].mean(axis=0) + col_offset[-50:].mean(axis=0))

bg = row_prof[:, None, :] + col_offset[None, :, :]

# Check shadow law! Pick shadow pixels in [500:1500, 500:1500] and see how R, G, B relate to bg!
crop = img[500:1500, 500:1500]
cbg = bg[500:1500, 500:1500]
rat = crop / np.maximum(cbg, 1.0)
# Project crop onto cbg direction per pixel:
# s = (crop . cbg) / (cbg . cbg)
s = np.sum(crop * cbg, axis=2) / np.sum(cbg * cbg, axis=2)
perp = np.linalg.norm(crop - s[:, :, None] * cbg, axis=2)

print("Top margin s quantiles:", np.quantile((np.sum(img[:50]*bg[:50], axis=2)/np.sum(bg[:50]**2, axis=2)), [0.001, 0.01, 0.5, 0.99, 0.999]))
print("Top margin perp quantiles:", np.quantile(np.linalg.norm(img[:50] - (np.sum(img[:50]*bg[:50], axis=2)/np.sum(bg[:50]**2, axis=2))[:,:,None]*bg[:50], axis=2), [0.5, 0.99, 0.999, 1.0]))

# Look at crop s and perp on that brown photo piece!
# Save visual of s and perp and a candidate mask:
# Piece pixel if: s > 1.06 OR s < 0.72 OR perp > 9.0
mask_crop = (s > 1.065) | (s < 0.72) | (perp > 8.5)
cv2.imwrite("crop_mask_raw.png", (mask_crop.astype(np.uint8) * 255))
cv2.imwrite("crop_perp.png", np.clip(perp * 10, 0, 255).astype(np.uint8))
cv2.imwrite("crop_s.png", np.clip(s * 128, 0, 255).astype(np.uint8))
print("Saved crop diagnostics.")
