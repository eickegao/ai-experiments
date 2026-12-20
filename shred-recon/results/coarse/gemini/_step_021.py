import numpy as np
import cv2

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

# Detect red vertical margin line in c480 and c312!
# Red line has R >> G and R >> B relative to cream [238, 248, 255] (i.e. G_drop > B_drop and R stays high ~ 210-240 while G,B drop!)
for name, arr in [("c480", c480), ("c312", c312)]:
    red_pieces = []
    for i, p in enumerate(arr):
        # Look for vertical column where R - G > 25 (cream has R - G = 7, dark blue ink has R - G ~ 17 or negative, red line/heart has R - G > 40)
        rg_diff = p[2:-2, 2:-2, 2].astype(int) - p[2:-2, 2:-2, 1].astype(int)
        col_red = (rg_diff > 30).mean(axis=0) # fraction of height that is red at each x
        if col_red.max() > 0.3:
            x_pos = np.argmax(col_red) + 2
            red_pieces.append((i, x_pos, round(float(col_red.max()), 3)))
    print(f"{name} red vertical line pieces:", red_pieces)

# Now check the horizontal light-blue ruled lines!
# On cream [238, 248, 255], light blue ruled line has B close to 235-245 while R drops more than B!
# Wait: let's inspect exact BGR of a ruled line on a piece with ruled lines and NO ink (or median across x)!
sample = c480[0]
med_by_y = np.median(sample[:, 4:-4, :], axis=1) # (480, 3)
diffs_y = np.abs(med_by_y - np.array([238, 248, 255])).sum(axis=1)
ruled_ys = np.where(diffs_y > 4)[0]
print("Sample piece 0 ruled y positions:", ruled_ys)
for y in ruled_ys[:10]:
    print(f"  y={y}: median BGR={med_by_y[y]}")
