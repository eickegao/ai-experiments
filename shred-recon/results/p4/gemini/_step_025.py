import numpy as np
import cv2

data = np.load("pieces_extracted.npz")
clean = data["clean"] # (1512, 320, 32, 3) BGR
raw = data["raw"]
is_bot = data["is_bottom"]
meta = data["meta"]

fx = np.abs((meta[:, 0] % 1.0) - 0.5)
fy = np.abs((meta[:, 1] % 1.0) - 0.5)
print("After pm-centering: count with fx>0.08 or fy>0.08:", ((fx > 0.08) | (fy > 0.08)).sum())
bad_idx = np.where((fx > 0.08) | (fy > 0.08))[0]
for bi in bad_idx:
    print(f"  piece {bi}: cx={meta[bi,0]:.2f}, cy={meta[bi,1]:.2f}, L={meta[bi,4]}")

# NOW let's inspect the color distribution of the 1512 pieces to see the 4 pages!
# For each piece, look at interior pixels [4:L-4, 2:30, :] and compute:
# - 75th percentile BGR (dominant paper background color!)
# - fraction of pixels matching pure white, cream, etc.
p80 = np.zeros((len(clean), 3), dtype=np.float32)
p50 = np.zeros((len(clean), 3), dtype=np.float32)
p20 = np.zeros((len(clean), 3), dtype=np.float32)
for i in range(len(clean)):
    L = 312 if is_bot[i] else 320
    sub = clean[i, 4:L-4, 2:30, :].reshape(-1, 3)
    p80[i] = np.percentile(sub, 80, axis=0)
    p50[i] = np.percentile(sub, 50, axis=0)
    p20[i] = np.percentile(sub, 20, axis=0)

# Look at histogram / clusters of p80 (dominant background BGR of each piece)!
from collections import Counter
rounded_bg = [tuple(int(round(x / 2.0) * 2) for x in row) for row in p80]
print("\nTop 25 dominant background BGRs (quantized by 2) across 1512 pieces:")
for col, cnt in Counter(rounded_bg).most_common(25):
    print(f"  BGR={col}: {cnt} pieces")
