import cv2
import numpy as np

img = cv2.imread("tray.png").astype(np.float32)
B, G, R = img[:,:,0], img[:,:,1], img[:,:,2]

# Check pure wood: d1 = G - B (== 48 on wood), d2 = R - G (== 50 on wood)
# In multiplicative shadow alpha * (B_w, B_w+48, B_w+98):
# d1 = 48 * alpha, d2 = 50 * alpha!
# Or if shadow is black overlay (1-a)*wood: ALSO d1 = 48*(1-a), d2 = 50*(1-a)!
# Check crop [500:1500, 500:1500] shadow pixels!
cB, cG, cR = B[500:1500, 500:1500], G[500:1500, 500:1500], R[500:1500, 500:1500]
d1 = cG - cB
d2 = cR - cG

# If wood+shadow satisfies d1 / 48 ≈ d2 / 50 with alpha = (d1 + d2) / 98 in [0.65, 1.02]:
alpha = (d1 + d2) / 98.0
line_err = np.abs(50.0 * d1 - 48.0 * d2) / np.hypot(50.0, 48.0)

# Let's check pure margins first:
mB, mG, mR = B[:50], G[:50], R[:50]
md1, md2 = mG - mB, mR - mG
print("Margin max |d1 - 48|:", np.max(np.abs(md1 - 48)), "max |d2 - 50|:", np.max(np.abs(md2 - 50)))
print("Margin quantiles of B:", np.quantile(mB, [0.0, 0.01, 0.5, 0.99, 1.0]))

# Wait! In shadow, is alpha = (d1+d2)/98 < 1, or is shadow subtractive (d1=48, d2=50)? Let's check!
shadow_cand = (line_err < 3.0) & (alpha > 0.5) & (alpha < 0.95)
print("Shadow pixels count in crop:", shadow_cand.sum())
if shadow_cand.sum() > 0:
    print("Shadow alpha quantiles:", np.quantile(alpha[shadow_cand], [0.01, 0.1, 0.5, 0.9]))
    print("Shadow cB / alpha quantiles:", np.quantile(cB[shadow_cand] / alpha[shadow_cand], [0.01, 0.1, 0.5, 0.9, 0.99]))

# Test wood_or_shadow mask:
# A pixel can ONLY be wood or shadow if:
# 1) line_err < 2.0 (since 50*d1 - 48*d2 == 0 up to +/-1 rounding -> max |50*(+-0.5) - 48*(+-0.5)| / 69.3 <= 1.0!)
# 2) alpha in [0.60, 1.03]
# 3) B / alpha in [50, 125] (since wood B is in [51, 117])!
wood_or_shadow = (line_err < 2.2) & (alpha > 0.60) & (alpha < 1.03) & ((cB / np.maximum(alpha, 0.1)) > 48) & ((cB / np.maximum(alpha, 0.1)) < 125)
piece_mask = ~wood_or_shadow
cv2.imwrite("crop_exact_mask.png", piece_mask.astype(np.uint8) * 255)
print("Piece fraction in crop:", piece_mask.mean())
