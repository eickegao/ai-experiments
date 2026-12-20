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

# Let's test robust rectangle fitting:
# Given binary mask of pixels (ys, xs) in global coords:
# 1. PCA on (xs, ys) gives accurate initial major axis u = (cos t, sin t) and minor axis v = (-sin t, cos t)!
#Wait: for a uniform rectangle of size W x H (96 x 480), var along major = (L^2 - 1)/12, var along minor = (W^2 - 1)/12.
# Even better: optimize angle theta around PCA angle to minimize soft/quantile bounding box or fit L1 lines to boundary points!
def fit_piece_rect(ys, xs, target_w, target_l):
    pts = np.column_stack([xs, ys]).astype(np.float64)
    mean = pts.mean(axis=0)
    centered = pts - mean
    cov = np.cov(centered, rowvar=False)
    eigvals, eigvecs = np.linalg.eigh(cov)
    # major axis is eigvecs[:, 1]
    u = eigvecs[:, 1]
    theta0 = np.arctan2(u[1], u[0])
    
    # Refine theta by finding boundary pixels and fitting L1 lines to the two long sides!
    # Project all mask pixels onto minor axis v = (-sin t, cos t) and major axis u = (cos t, sin t)
    best_theta = theta0
    for _ in range(3):
        c, s = np.cos(best_theta), np.sin(best_theta)
        proj_u = centered[:, 0] * c + centered[:, 1] * s
        proj_v = -centered[:, 0] * s + centered[:, 1] * c
        # Check boundary points along long sides: |proj_u| < target_l * 0.45 and |proj_v| near target_w / 2
        # Actually, for each integer bin of proj_u, take min and max proj_v!
        bins = np.round(proj_u).astype(int)
        valid = np.abs(bins) <= int(target_l * 0.45)
        b_valid = bins[valid]
        v_valid = proj_v[valid]
        # Group by bin using sorting
        order = np.argsort(b_valid)
        b_sorted = b_valid[order]
        v_sorted = v_valid[order]
        uniq_b, idx_start = np.unique(b_sorted, return_index=True)
        min_v = np.minimum.reduceat(v_sorted, idx_start)
        max_v = np.maximum.reduceat(v_sorted, idx_start)
        # Fit slope of min_v and max_v vs uniq_b using median/Theil-Sen or L1!
        # Slope dv/du tells us delta_theta!
        # Wait: use Huber / L1 linear regression
        pts_top = np.column_stack([uniq_b, min_v]).astype(np.float32)
        pts_bot = np.column_stack([uniq_b, max_v]).astype(np.float32)
        vx1, vy1, _, _ = cv2.fitLine(pts_top, cv2.DIST_L1, 0, 0.01, 0.01)
        vx2, vy2, _, _ = cv2.fitLine(pts_bot, cv2.DIST_L1, 0, 0.01, 0.01)
        slope1 = float(vy1[0] / vx1[0])
        slope2 = float(vy2[0] / vx2[0])
        dtheta = 0.5 * (np.arctan(slope1) + np.arctan(slope2))
        best_theta += dtheta

    # Now compute exact center along u and v using robust quantiles / edge medians!
    c, s = np.cos(best_theta), np.sin(best_theta)
    proj_u = centered[:, 0] * c + centered[:, 1] * s
    proj_v = -centered[:, 0] * s + centered[:, 1] * c
    
    # Along v (width 96): use middle 90% of u, find median of (min_v + max_v)/2 across u-bins!
    bins_u = np.round(proj_u).astype(int)
    valid_u = np.abs(bins_u) <= int(target_l * 0.45)
    bu, vu = bins_u[valid_u], proj_v[valid_u]
    order = np.argsort(bu)
    bu, vu = bu[order], vu[order]
    _, idx = np.unique(bu, return_index=True)
    v_min_med = np.median(np.minimum.reduceat(vu, idx))
    v_max_med = np.median(np.maximum.reduceat(vu, idx))
    center_v = 0.5 * (v_min_med + v_max_med)
    span_v = v_max_med - v_min_med + 1.0

    # Along u (length 480 or 312): use middle 85% of v, find median of (min_u + max_u)/2 across v-bins!
    bins_v = np.round(proj_v - center_v).astype(int)
    valid_v = np.abs(bins_v) <= int(target_w * 0.42)
    bv, uv = bins_v[valid_v], proj_u[valid_v]
    order = np.argsort(bv)
    bv, uv = bv[order], uv[order]
    _, idx = np.unique(bv, return_index=True)
    u_min_med = np.median(np.minimum.reduceat(uv, idx))
    u_max_med = np.median(np.maximum.reduceat(uv, idx))
    center_u = 0.5 * (u_min_med + u_max_med)
    span_u = u_max_med - u_min_med + 1.0

    cx = mean[0] + center_u * c - center_v * s
    cy = mean[1] + center_u * s + center_v * c
    return cx, cy, best_theta, span_v, span_u

spans_v, spans_u_480, spans_u_312 = [], [], []
for i in range(1, num_labels):
    x, y, w, h, area = stats[i]
    ys_loc, xs_loc = np.where(labels[y:y+h, x:x+w] == i)
    target_l = 312 if area < 38000 else 480
    cx, cy, theta, sv, su = fit_piece_rect(ys_loc + y, xs_loc + x, 96, target_l)
    spans_v.append(sv)
    if target_l == 480:
        spans_u_480.append(su)
    else:
        spans_u_312.append(su)

print("span_v min/med/max:", np.min(spans_v), np.median(spans_v), np.max(spans_v))
print("span_u_480 min/med/max:", np.min(spans_u_480), np.median(spans_u_480), np.max(spans_u_480))
print("span_u_312 min/med/max:", np.min(spans_u_312), np.median(spans_u_312), np.max(spans_u_312))
