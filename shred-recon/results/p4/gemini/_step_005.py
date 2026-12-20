import cv2
import numpy as np

img = cv2.imread("tray.png").astype(np.float32)
H, W, C = img.shape

# Check vignette across x in top & bottom margins, and across y in left & right margins
top_x = img[:60, :, :].mean(axis=0) # (W, 3)
bot_x = img[-60:, :, :].mean(axis=0) # (W, 3)
print("Top x center vs corner:", top_x[W//2], top_x[10])
print("Top_x - Bot_x std:", np.std(top_x - bot_x))

# Check if vignette is radial or separable!
# Smooth top_x across x (e.g. gaussian sigma=100)
from scipy.ndimage import gaussian_filter1d
top_x_smooth = gaussian_filter1d(top_x, sigma=100, axis=0)
print("Residual std of top_margin after subtracting smooth x:", np.std(img[:60, :, :] - img[:60, :60, :].mean(axis=1, keepdims=True) - (top_x_smooth[None, :, :] - top_x_smooth[:60].mean(axis=0)[None, None, :])))
