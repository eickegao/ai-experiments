import cv2
import numpy as np

img = cv2.imread("tray.png")
b, g, r = img[:,:,0].astype(np.int16), img[:,:,1].astype(np.int16), img[:,:,2].astype(np.int16)

# Check G - B and R - G on top row (is top row completely empty?)
print("top row G-B min/max:", (g[0] - b[0]).min(), (g[0] - b[0]).max())
print("top row R-G min/max:", (r[0] - g[0]).min(), (r[0] - g[0]).max())
print("left col G-B min/max:", (g[:,0] - b[:,0]).min(), (g[:,0] - b[:,0]).max())
print("left col R-G min/max:", (r[:,0] - g[:,0]).min(), (r[:,0] - g[:,0]).max())

# Check across a horizontal row vs vertical col!
# Wait: does wood grain depend only on y and a linear x slope?
diff_col = b[:, 0].astype(np.float64) - b[:, -1].astype(np.float64)
print("left minus right col B min/max/mean:", diff_col.min(), diff_col.max(), diff_col.mean())
diff_row = b[0, :].astype(np.float64) - b[-1, :].astype(np.float64)
print("top minus bottom row B min/max/mean:", diff_row.min(), diff_row.max(), diff_row.mean())
