import cv2
import numpy as np

img = cv2.imread("tray.png")
b, g, r = img[:,:,0].astype(np.int16), img[:,:,1].astype(np.int16), img[:,:,2].astype(np.int16)

# Check if exact wood background B(y, x) is separable or exact formula!
# On top 20 rows (all exact bg?), check B(y, x) - B(y, 0)
print("top 10 rows exact bg:", ((g[:10] - b[:10] == 48) & (r[:10] - g[:10] == 50)).all())
for y in [0, 1, 2, 5, 100, 1000]:
    mask = (g[y] - b[y] == 48) & (r[y] - g[y] == 50)
    # compare b[y, mask] - b[0, mask]
    diff = b[y, mask] - b[0, mask]
    print(f"y={y}: diff min={diff.min()}, max={diff.max()}, std={diff.std():.3f}")
