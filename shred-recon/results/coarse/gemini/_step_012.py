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
    # Output shape (H, W, 3), where H is along u (cos theta, sin theta), W is along v (-sin theta, cos theta)
    # Wait: let's check determinant so we don't mirror!
    # In image coords (x right, y down):
    # If x_out in [0..W-1] goes along v_vec, y_out in [0..H-1] goes along u_vec:
    # For right-handed (no reflection): det([v_vec, u_vec]) should be +1!
    # Let u_vec = (cos theta, sin theta) [downward when theta = pi/2].
    # Then for x_out to point right when y_out points down (theta=pi/2):
    # v_vec should be (sin theta, -cos theta)! Let's check det:
    # [ sin t   cos t ]
    # [-cos t   sin t ] -> det = sin^2 t + cos^2 t = +1! NO MIRRORING!
    c, s = np.cos(theta), np.sin(theta)
    vx, vy = s, -c
    ux, uy = c, s
    # Map output pixel (ix, iy) -> (cx + (ix - (W-1)/2)*vx + (iy - (H-1)/2)*ux, ...)
    # Let's build inverse affine or forward affine for warpAffine with WARP_INVERSE_MAP!
    x0 = cx - 0.5 * (W - 1) * vx - 0.5 * (H - 1) * ux
    y0 = cy - 0.5 * (W - 1) * vy - 0.5 * (H - 1) * uy
    M = np.array([
        [vx, ux, x0],
        [vy, uy, y0]
    ], dtype=np.float32)
    patch = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR + cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
    return patch

# Extract all 360 pieces and save metadata + check border pixels & dominant light background color!
pieces = []
bg_colors = []
for i in range(1, num_labels):
    x, y, w, h, area = stats[i]
    ys_loc, xs_loc = np.where(labels[y:y+h, x:x+w] == i)
    H = 312 if area < 38000 else 480
    W = 96
    cx, cy, theta = fit_piece_rect(ys_loc + y, xs_loc + x, W, H)
    patch = extract_piece(img, cx, cy, theta, W, H)
    pieces.append((patch, H, cx, cy, theta))
    # Check 90th percentile BGR of interior pixels [4:-4, 4:-4]
    interior = patch[4:-4, 4:-4]
    # Take pixels that are relatively bright (sum > 600)
    bright = interior[interior.sum(axis=2) > 600]
    if len(bright) > 100:
        med_bgr = np.median(bright, axis=0)
    else:
        med_bgr = np.array([-1, -1, -1])
    bg_colors.append(med_bgr)

bg_colors = np.array(bg_colors)
valid_bg = bg_colors[bg_colors[:,0] >= 0]
print("Pieces with bright pixels:", len(valid_bg), "out of", len(pieces))
# Round and count unique median BGRs!
rounded = np.round(valid_bg).astype(int)
uniq, counts = np.unique(rounded, axis=0, return_counts=True)
order = np.argsort(-counts)
for u, c in zip(uniq[order[:20]], counts[order[:20]]):
    print(f"  BGR {u}: {c} pieces")

# Also check border pixel bleed on a pure white piece (BGR [255,255,255])!
white_idx = np.where((rounded == [255, 255, 255]).all(axis=1))[0][0]
# map back to pieces index
valid_indices = np.where(bg_colors[:,0] >= 0)[0]
p_white = pieces[valid_indices[white_idx]][0]
print("White piece col 0,1,2,93,94,95 median BGR:")
for col in [0, 1, 2, 93, 94, 95]:
    print(f"  col {col}: {np.median(p_white[10:-10, col], axis=0)}")
print("White piece row 0,1,2,-3,-2,-1 median BGR:")
for row in [0, 1, 2, -3, -2, -1]:
    print(f"  row {row}: {np.median(p_white[row, 10:-10], axis=0)}")
