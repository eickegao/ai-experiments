import cv2
import numpy as np

img = cv2.imread("tray.png")
b, g, r = img[:,:,0].astype(np.int16), img[:,:,1].astype(np.int16), img[:,:,2].astype(np.int16)
gb = g - b
rg = r - g
wood_or_shadow = (gb >= 28) & (gb <= 50) & (rg >= 30) & (rg <= 52) & (np.abs(50 * gb - 48 * rg) <= 110)
fg = (~wood_or_shadow).astype(np.uint8) * 255
fg_clean = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (7, 7)))
fg_clean = cv2.morphologyEx(fg_clean, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5)))

num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(fg_clean)

def fit_piece_rect(ys, xs, target_w, target_l):
    pts = np.column_stack([xs, ys]).astype(np.float64)
    mean = pts.mean(axis=0)
    centered = pts - mean
    cov = np.cov(centered, rowvar=False)
    _, eigvecs = np.linalg.eigh(cov)
    u = eigvecs[:, 1]
    best_theta = np.arctan2(u[1], u[0])
    for _ in range(3):
        c, s = np.cos(best_theta), np.sin(best_theta)
        proj_u = centered[:, 0] * c + centered[:, 1] * s
        proj_v = -centered[:, 0] * s + centered[:, 1] * c
        bins = np.round(proj_u).astype(int)
        valid = np.abs(bins) <= int(target_l * 0.45)
        bu, vu = bins[valid], proj_v[valid]
        order = np.argsort(bu)
        bu, vu = bu[order], vu[order]
        uniq_b, idx = np.unique(bu, return_index=True)
        min_v = np.minimum.reduceat(vu, idx)
        max_v = np.maximum.reduceat(vu, idx)
        vx1, vy1, _, _ = cv2.fitLine(np.column_stack([uniq_b, min_v]).astype(np.float32), cv2.DIST_L1, 0, 0.01, 0.01)
        vx2, vy2, _, _ = cv2.fitLine(np.column_stack([uniq_b, max_v]).astype(np.float32), cv2.DIST_L1, 0, 0.01, 0.01)
        dtheta = 0.5 * (np.arctan(float(vy1[0]/vx1[0])) + np.arctan(float(vy2[0]/vx2[0])))
        best_theta += dtheta

    c, s = np.cos(best_theta), np.sin(best_theta)
    proj_u = centered[:, 0] * c + centered[:, 1] * s
    proj_v = -centered[:, 0] * s + centered[:, 1] * c
    bins_u = np.round(proj_u).astype(int)
    valid_u = np.abs(bins_u) <= int(target_l * 0.45)
    bu, vu = bins_u[valid_u], proj_v[valid_u]
    order = np.argsort(bu)
    bu, vu = bu[order], vu[order]
    _, idx = np.unique(bu, return_index=True)
    center_v = 0.5 * (np.median(np.minimum.reduceat(vu, idx)) + np.median(np.maximum.reduceat(vu, idx)))

    bins_v = np.round(proj_v - center_v).astype(int)
    valid_v = np.abs(bins_v) <= int(target_w * 0.42)
    bv, uv = bins_v[valid_v], proj_u[valid_v]
    order = np.argsort(bv)
    bv, uv = bv[order], uv[order]
    _, idx = np.unique(bv, return_index=True)
    center_u = 0.5 * (np.median(np.minimum.reduceat(uv, idx)) + np.median(np.maximum.reduceat(uv, idx)))

    cx = mean[0] + center_u * c - center_v * s
    cy = mean[1] + center_u * s + center_v * c
    return cx, cy, best_theta

def extract_piece(img, cx, cy, theta, W, H):
    c, s = np.cos(theta), np.sin(theta)
    vx, vy = s, -c
    ux, uy = c, s
    x0 = cx - 0.5 * (W - 1) * vx - 0.5 * (H - 1) * ux
    y0 = cy - 0.5 * (W - 1) * vy - 0.5 * (H - 1) * uy
    M = np.array([[vx, ux, x0], [vy, uy, y0]], dtype=np.float32)
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR + cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)

patches_480 = []
meta_480 = []
patches_312 = []
meta_312 = []

for i in range(1, num_labels):
    x, y, w, h, area = stats[i]
    ys_loc, xs_loc = np.where(labels[y:y+h, x:x+w] == i)
    H = 312 if area < 38000 else 480
    W = 96
    cx, cy, theta = fit_piece_rect(ys_loc + y, xs_loc + x, W, H)
    patch = extract_piece(img, cx, cy, theta, W, H)
    if H == 480:
        patches_480.append(patch)
        meta_480.append([i, cx, cy, theta])
    else:
        patches_312.append(patch)
        meta_312.append([i, cx, cy, theta])

patches_480 = np.array(patches_480, dtype=np.uint8) # (288, 480, 96, 3)
patches_312 = np.array(patches_312, dtype=np.uint8) # (72, 312, 96, 3)
np.savez_compressed("pieces.npz",
                    patches_480=patches_480, meta_480=np.array(meta_480),
                    patches_312=patches_312, meta_312=np.array(meta_312))
print("Saved pieces.npz:", patches_480.shape, patches_312.shape)

# Check cream paper [238, 248, 255] count in 480 and 312!
def count_cream(patches):
    cnt = 0
    idxs = []
    for k, p in enumerate(patches):
        interior = p[2:-2, 2:-2]
        # fraction of pixels within 3 of [238, 248, 255]
        cream_mask = (np.abs(interior[:,:,0].astype(int) - 238) <= 3) & \
                     (np.abs(interior[:,:,1].astype(int) - 248) <= 3) & \
                     (np.abs(interior[:,:,2].astype(int) - 255) <= 3)
        if cream_mask.mean() > 0.2:
            cnt += 1
            idxs.append(k)
    return cnt, idxs

c480, idx480 = count_cream(patches_480)
c312, idx312 = count_cream(patches_312)
print(f"Cream pieces: 480->{c480} (expected 72), 312->{c312} (expected 18)")
