import cv2
import numpy as np
from scipy.ndimage import gaussian_filter

img = cv2.imread("tray.png").astype(np.float32)
H, W, C = img.shape

# Check RGB direction of wood across top, bottom, left, right 50px margins!
margins = np.concatenate([
    img[:50, :, :].reshape(-1, 3),
    img[-50:, :, :].reshape(-1, 3),
    img[:, :50, :].reshape(-1, 3),
    img[:, -50:, :].reshape(-1, 3)
], axis=0)

mean_wood = margins.mean(axis=0)
u_wood = mean_wood / np.linalg.norm(mean_wood)
print("mean_wood BGR:", mean_wood, "u_wood:", u_wood)

# Project margins onto u_wood:
proj_m = margins @ u_wood
perp_m = np.linalg.norm(margins - proj_m[:, None] * u_wood[None, :], axis=1)
print("All 4 margins perp_m quantiles (50, 99, 99.9, max):", np.quantile(perp_m, [0.5, 0.99, 0.999, 1.0]))
print("All 4 margins proj_m quantiles (0, 1, 50, 99, 100):", np.quantile(proj_m, [0.0, 0.01, 0.5, 0.99, 1.0]))

# Fit affine line in RGB as function of proj_m just in case chromaticity shifts slightly with wood brightness!
# margins ≈ a * proj_m + b
A = np.vstack([proj_m, np.ones_like(proj_m)]).T
coef, _, _, _ = np.linalg.lstsq(A, margins, rcond=None) # (2, 3)
pred_m = A @ coef
aff_err = np.linalg.norm(margins - pred_m, axis=1)
print("Affine RGB line err quantiles (50, 99, 99.9, max):", np.quantile(aff_err, [0.5, 0.99, 0.999, 1.0]))
print("Affine coef:", coef)
