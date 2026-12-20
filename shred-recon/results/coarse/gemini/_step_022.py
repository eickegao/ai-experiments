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

# Check the 5 red vertical line pieces first! They span rows 0, 1, 2, 3 (in c480) and row 4 (in c312)!
# On the upright page, the red vertical line is on the LEFT margin, so blue ruled lines go to the RIGHT of the red line (or extend all the way right, and stop on the left)!
red480_idxs = [8, 24, 37, 53]
for idx in red480_idxs + [None]:
    p = c312[3] if idx is None else c480[idx]
    name = "c312[3]" if idx is None else f"c480[{idx}]"
    # Check blue ruled line strength on left half (cols 4..40) vs right half (cols 55..91)
    # Light blue ruled line has B - R around +27 (whereas cream has B - R = -17)!
    br_left = (p[4:-4, 4:40, 0].astype(int) - p[4:-4, 4:40, 2].astype(int) > 10).sum()
    br_right = (p[4:-4, 55:91, 0].astype(int) - p[4:-4, 55:91, 2].astype(int) > 10).sum()
    # If br_right > br_left, it's upright (0 deg); else flip 180 deg!
    p_up = p if br_right >= br_left else p[::-1, ::-1]
    rot = 0 if br_right >= br_left else 1
    # Now find exact y coordinates of blue ruled lines on right half (cols 55..91) where B - R > 15
    br_prof = np.median(p_up[:, 55:91, 0].astype(float) - p_up[:, 55:91, 2].astype(float), axis=1)
    ys = np.where(br_prof > 15)[0]
    # Group consecutive ys into line centers
    centers = []
    if len(ys) > 0:
        grp = [ys[0]]
        for y in ys[1:]:
            if y == grp[-1] + 1:
                grp.append(y)
            else:
                centers.append(np.mean(grp))
                grp = [y]
        centers.append(np.mean(grp))
    mods = [round(c % 88, 2) for c in centers]
    print(f"{name} (rot={rot}, br_L={br_left}, br_R={br_right}): centers={[round(c,1) for c in centers]}, mod88={mods}")
