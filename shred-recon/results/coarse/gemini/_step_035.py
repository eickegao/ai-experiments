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

w480 = p480[[not is_cream(p) for p in p480]]
w312 = p312[[not is_cream(p) for p in p312]]

doodle_colors = np.array([
    [10, 214, 255], [3, 183, 255], [143, 157, 42], [236, 56, 131],
    [83, 70, 38], [70, 57, 230], [255, 134, 58], [7, 86, 251], [97, 162, 244]
])
invoice_exact = np.array([
    [121, 78, 31], [245, 238, 232] # strict navy & zebra tint ONLY on invoice!
])

def split_pools(patches, name):
    doodle_idx, inv_strict_idx, photo_idx, text_only_idx, blank_idx = [], [], [], [], []
    for i, p in enumerate(patches):
        sub = p[2:-2, 2:-2].astype(int)
        nw_mask = (255 - sub).max(axis=2) > 4
        if nw_mask.sum() == 0:
            blank_idx.append(i)
            continue
        pix = sub[nw_mask]
        d_m = (np.abs(pix[:, None, :] - doodle_colors[None, :, :]).max(axis=2) <= 2).any(axis=1).sum()
        i_m = (np.abs(pix[:, None, :] - invoice_exact[None, :, :]).max(axis=2) <= 2).any(axis=1).sum()
        gray_frac = ((np.abs(pix[:,0] - pix[:,1]) <= 3) & (np.abs(pix[:,1] - pix[:,2]) <= 3)).mean()
        if d_m >= 20:
            doodle_idx.append(i)
        elif i_m >= 15:
            inv_strict_idx.append(i)
        elif gray_frac < 0.75:
            photo_idx.append(i)
        else:
            text_only_idx.append(i)
    print(f"{name}: doodle={len(doodle_idx)}, inv_strict={len(inv_strict_idx)}, photo={len(photo_idx)}, gray_text_only={len(text_only_idx)}, blank={len(blank_idx)}")
    return doodle_idx, inv_strict_idx, photo_idx, text_only_idx, blank_idx

d4, i4, ph4, t4, b4 = split_pools(w480, "w480")
d3, i3, ph3, t3, b3 = split_pools(w312, "w312")

# Let's check the photo pieces! Why are there 27 in w480 and 0 or 3 in w312? Wait: why were there 3 in ph3?
for idx in ph3:
    sub = w312[idx, 2:-2, 2:-2].astype(int)
    pix = sub[(255 - sub).max(axis=2) > 4]
    print(f"w312 photo[{idx}]: n_pix={len(pix)}, median BGR={np.median(pix, axis=0)}, min BGR={pix.min(axis=0)}")

# Also check font color / minimum gray value in gray_text_only of w480 and w312!
# Does Photo Caption use a different text gray level (e.g. [50,50,50] serif/italic) vs Invoice ([34,34,34] or [0,0,0] sans-serif)?
print("--- w312 gray_text_only min BGR & pixel counts ---")
for idx in t3:
    sub = w312[idx, 2:-2, 2:-2].astype(int)
    pix = sub[(255 - sub).max(axis=2) > 4]
    # find top 3 darkest gray values
    vals = np.sort(pix[:, 0])[:20]
    print(f"  w312[{idx:2d}]: n={len(pix):4d}, darkest10_mean={vals[:10].mean():.1f}, min={pix.min(axis=0)}, y_range=({np.where((255-sub).max(axis=2)>15)[0].min()}, {np.where((255-sub).max(axis=2)>15)[0].max()})")
