import numpy as np

data = np.load("pieces.npz")
p480 = data["patches_480"]
def is_cream(p):
    interior = p[2:-2, 2:-2]
    m = (np.abs(interior[:,:,0].astype(int) - 238) <= 3) & \
        (np.abs(interior[:,:,1].astype(int) - 248) <= 3) & \
        (np.abs(interior[:,:,2].astype(int) - 255) <= 3)
    return m.mean() > 0.2
w480 = p480[[not is_cream(p) for p in p480]]

for idx in [206, 129, 65, 112, 204, 76, 27, 31]:
    sub = w480[idx, 2:-2, 2:-2].astype(int)
    nw = (255 - sub).max(axis=2) > 4
    ys, xs = np.where(nw)
    pix = sub[nw]
    print(f"w480[{idx:3d}]: count={len(pix):5d}, x_range=({xs.min()},{xs.max()}), y_range=({ys.min()},{ys.max()}), med_BGR={np.median(pix,axis=0).round(0)}, min_BGR={pix.min(axis=0)}")
