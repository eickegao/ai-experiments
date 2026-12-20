import cv2
import numpy as np
from scipy.ndimage import gaussian_filter

img = cv2.imread("tray.png").astype(np.float32)
H, W, C = img.shape

# Build an accurate background model:
# Note: wood grain is horizontal bands (1D function of y) modulated by a smooth 2D vignette/illumination!
# Let's check if img_bg(y, x, c) = row_profile(y, c) * vig(y, x, c) or + offset.
# First estimate row_profile from left & right 70px margins:
margin_lr = np.concatenate([img[:, :70, :], img[:, -70:, :]], axis=1)
row_prof = np.median(margin_lr, axis=1) # (H, 3)

# Divide img by row_prof to remove horizontal wood bands!
ratio = img / np.maximum(row_prof[:, None, :], 1.0)
# Let's check what `ratio` looks like on a 64x64 grid of 75th-percentile or mode around 1.0
# Wait: on wood (no piece, no shadow), ratio should be ~1.0 (slightly >1 in center due to vignette!)
# Let's check top/bottom margins of ratio:
print("Top margin ratio quantiles:", np.quantile(ratio[:70, :, :], [0.05, 0.5, 0.95]))

# For each 128x128 block, wood pixels have R/G/B ratios close to 1 (i.e. max_c |ratio_c - mean_ratio| < 0.05)
# and mean_ratio close to 1.0 (between 0.92 and 1.15).
chrom_spread = np.max(ratio, axis=2) - np.min(ratio, axis=2)
mean_rat = np.mean(ratio, axis=2)
wood_cand = (chrom_spread < 0.06) & (mean_rat > 0.93) & (mean_rat < 1.15)
print("Fraction of pixels classified as pure wood candidate:", wood_cand.mean())

# Fit smooth 2D vignette from wood_cand pixels by block-median (64x64 blocks)
bh, bw = 64, 64
gh, gw = H // bh, W // bw
grid_vig = np.ones((gh, gw, 3), dtype=np.float32)
for iy in range(gh):
    for ix in range(gw):
        sub_m = wood_cand[iy*bh:(iy+1)*bh, ix*bw:(ix+1)*bw]
        sub_r = ratio[iy*bh:(iy+1)*bh, ix*bw:(ix+1)*bw]
        if sub_m.sum() > 50:
            # Take 70th percentile to avoid shadow tails! Wait: pure wood has symmetric noise std ~0.02,
            # let's check median vs 60th percentile on margin blocks first
            grid_vig[iy, ix] = np.median(sub_r[sub_m], axis=0)

# Smooth grid_vig and upsample
for c in range(3):
    grid_vig[:, :, c] = gaussian_filter(grid_vig[:, :, c], sigma=1.5)
vig_full = cv2.resize(grid_vig, (W, H), interpolation=cv2.INTER_CUBIC)
bg = row_prof[:, None, :] * vig_full

# Check residual on pure margins!
res_top = img[:70, :, :] - bg[:70, :, :]
res_left = img[:, :70, :] - bg[:, :70, :]
print("Bg residual std top:", np.std(res_top), "left:", np.std(res_left))
print("Center grid_vig:", grid_vig[gh//2, gw//2], "Corner grid_vig:", grid_vig[0, 0])

# Now let's inspect `img / bg` on crop [500:1500, 500:1500]!
rel = img[500:1500, 500:1500] / bg[500:1500, 500:1500]
rel_mean = np.mean(rel, axis=2)
rel_chrom = np.max(rel, axis=2) - np.min(rel, axis=2)

# Check values in shadows vs wood vs that brown photo piece!
# In shadows, rel_mean is < 1 (how low?) and rel_chrom is near 0!
print("Wood+shadow (rel_chrom < 0.06 & rel_mean <= 1.05) quantiles of rel_mean:",
      np.quantile(rel_mean[(rel_chrom < 0.06) & (rel_mean <= 1.05)], [0.001, 0.01, 0.05, 0.1, 0.5]))
