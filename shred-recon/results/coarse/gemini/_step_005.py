import cv2
import numpy as np

img = cv2.imread("tray.png")
b, g, r = img[:,:,0].astype(np.int16), img[:,:,1].astype(np.int16), img[:,:,2].astype(np.int16)

# Check where (G-B == 48) & (R-G == 50)
bg_exact = (g - b == 48) & (r - g == 50)
print("Fraction exact bg:", bg_exact.mean())

# What about multiplicative shadow on [B, B+48, B+98]?
# If shadow multiplies by factor s < 1, then (G-B)/(R-G) = 48/50 = 0.96!
# Let's inspect a 800x800 crop near top-left where there is a white piece and a brown fur piece!
# In tray_small (0.15x, 1172x1172): top-left has a white piece around x=50, y=50 (in full res ~330, 330)
# and a dog fur piece around x=260, y=55 in small -> full res x=1730, y=360
crop1 = img[100:800, 1400:2600]
cv2.imwrite("crop_test.png", crop1)

# Let's check (g-b) and (r-g) values in crop1!
cb, cg, cr = crop1[:,:,0].astype(np.int16), crop1[:,:,1].astype(np.int16), crop1[:,:,2].astype(np.int16)
not_exact = ~((cg - cb == 48) & (cr - cg == 50))
print("not_exact fraction in crop1:", not_exact.mean())

# Check ratio (cg - cb) / (cr - cg) or distance to line [s*B, s*(B+48), s*(B+98)]!
# Wait: if shadow multiplies [B0, B0+48, B0+98] by s, then 50*(G-B) - 48*(R-G) == 0!
shadow_err = np.abs(50 * (cg - cb) - 48 * (cr - cg))
print("shadow_err percentiles on not_exact:", np.percentile(shadow_err[not_exact], [0, 10, 25, 50, 75, 90]))

# Let's visualize exact bg, shadow, and piece!
vis = np.zeros_like(crop1)
vis[(cg - cb == 48) & (cr - cg == 50)] = [0, 0, 0] # exact wood
vis[not_exact & (shadow_err <= 60)] = [0, 0, 255] # likely shadow!
vis[not_exact & (shadow_err > 60)] = [255, 255, 255] # piece?
cv2.imwrite("crop_mask_vis.png", vis)
