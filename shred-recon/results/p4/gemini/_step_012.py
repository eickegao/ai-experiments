import cv2
import numpy as np
from scipy.ndimage import gaussian_filter

img = cv2.imread("tray.png").astype(np.float32)
H, W, C = img.shape

# Step 1: 1D row profile from left & right 50px
lr = np.concatenate([img[:, :50, :], img[:, -50:, :]], axis=1)
row_prof = np.mean(lr, axis=1) # (H, 3)

# Step 2: compute initial s0 and perp0 against row_prof
# Notice vignette might change color slightly or just brightness; let's compute per-channel smooth 2D gain!
rat = img / np.maximum(row_prof[:, None, :], 1.0)
# Pure wood pixels have max(rat)-min(rat) < 0.06 and mean(rat) > 0.93 and mean(rat) < 1.18
r_spread = np.max(rat, axis=2) - np.min(rat, axis=2)
r_mean = np.mean(rat, axis=2)
wood_mask = (r_spread < 0.055) & (r_mean > 0.94) & (r_mean < 1.18)

# Wait: earlier we saw truncating r_mean > 0.94 slightly biased the median upward by +0.02 where r_mean ~ 1.0.
# Why? Because shadows have r_mean in [0.70, 0.98]! How to avoid shadow bias without truncating wood noise?
# Notice wood noise in `rat` is ZERO-MEAN around the smooth 2D vignette if we look at `row_prof`!
#Wait: `row_prof` ALREADY contains the horizontal wood bands! Why did Top margin `rat` have quantiles [0.94, 1.14] earlier?!
# Let's check why Top margin `rat` had std ~ 0.05 earlier!
print("Top margin std of img - row_prof:", np.std(img[:50, :, :] - row_prof[:50, None, :]))
print("Top margin std of rat:", np.std(rat[:50, :, :]))
