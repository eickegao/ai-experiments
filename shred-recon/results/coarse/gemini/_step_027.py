import numpy as np
import cv2
from scipy.ndimage import gaussian_filter1d

data = np.load("pieces.npz")
p480 = data["patches_480"]
p312 = data["patches_312"]

def is_cream(p):
    interior = p[2:-2, 2:-2]
    m = (np.abs(interior[:,:,0].astype(int) - 238) <= 3) & \
        (np.abs(interior[:,:,1].astype(int) - 248) <= 3) & \
        (np.abs(interior[:,:,2].astype(int) - 255) <= 3)
    return m.mean() > 0.2

c480 = p480[[is_cream(p) for p in p480]]
c312 = p312[[is_cream(p) for p in p312]]
bg = np.array([238.0, 248.0, 255.0], dtype=np.float32)

# Check how unblending col 0 and col 95 works!
# On col 0 / col 95, if pixel is (1-a)*true_color + a*wood_color:
# Wait: on col 1 (1 px inside), there is ZERO wood bleed!
# And on blank paper pixels of col 0, col_0 - col_1 = a * (wood - paper), where wood - cream ~ [-163, -125, -82] (ratio ~ 2 : 1.53 : 1)!
# Even better: how do we estimate local wood bleed alpha at pixel y of col 95?
# Notice for cream paper AND dark blue ink, R - B is <= +17 (cream has R-B = +17, blue ruled line has R-B = -27, dark ink has R-B = -2)!
# Whereas wood has R - B = +98!!
# So if col_95 has R - B > col_94's (R - B) + 4, the excess (R - B) is PURELY from wood bleed alpha * (98 - (R_94 - B_94))!
# Let's test this wood-bleed removal on blank cream pieces first!
blank_c = [p for p in c480 if (np.abs(p[2:-2, 2:-2].astype(float) - bg).max(axis=-1) > 8).sum() == 0]
p0 = blank_c[0].astype(np.float32)
# Compare col 0 with col 1 on blank_c[0]:
diff01 = p0[10:30, 0, :] - p0[10:30, 1, :]
print("Sample col0 - col1 on blank piece:\n", np.round(diff01[:8], 1))
ratios = diff01[:, 0] / np.minimum(-1e-3, diff01[:, 2])
print("Ratio dB / dR where dR < -3:", np.round(diff01[diff01[:,2] < -3][:, 0] / diff01[diff01[:,2] < -3][:, 2], 2))
