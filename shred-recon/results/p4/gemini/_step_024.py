import cv2
import numpy as np

img = cv2.imread("tray.png")
B = img[:,:,0].astype(np.float32)
G = img[:,:,1].astype(np.float32)
R = img[:,:,2].astype(np.float32)

d1 = G - B
d2 = R - G
alpha = (d1 + d2) / 98.0
line_err = np.abs(50.0 * d1 - 48.0 * d2) / 69.3108938
B_norm = B / np.maximum(alpha, 0.1)

wood_or_shadow = (line_err < 1.6) & (alpha > 0.55) & (alpha < 1.02) & (B_norm > 25.0) & (B_norm < 150.0)
piece_mask = (~wood_or_shadow).astype(np.uint8)

num_cc, labels, stats, _ = cv2.connectedComponentsWithStats(piece_mask, connectivity=8)

intact = []
partials = []
for i in range(1, num_cc):
    area = stats[i, cv2.CC_STAT_AREA]
    if area < 5:
        continue
    x0, y0, w0, h0 = stats[i, :4]
    sub = (labels[y0:y0+h0, x0:x0+w0] == i).astype(np.uint8)
    cnts, _ = cv2.findContours(sub, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    pts = np.vstack(cnts)[:, 0, :].astype(np.float32)
    pts[:, 0] += x0
    pts[:, 1] += y0
    (cx, cy), (rw, rh), ang = cv2.minAreaRect(pts)
    s, l = min(rw, rh), max(rw, rh)
    item = {'id': i, 'area': area, 'pts': pts, 'cx': cx, 'cy': cy, 'short': s, 'long': l, 'rw': rw, 'rh': rh, 'ang': ang, 'merged': False}
    if l >= 310.5 and s >= 30.8:
        intact.append(item)
    else:
        partials.append(item)

partials.sort(key=lambda f: -f['area'])
merged_partials = []
for f in partials:
    if f['merged'] or f['area'] < 400:
        continue
    f['merged'] = True
    cur_pts = f['pts']
    changed = True
    while changed:
        changed = False
        (cx, cy), (rw, rh), ang = cv2.minAreaRect(cur_pts)
        box = cv2.boxPoints(((cx, cy), (rw, rh), ang))
        e0, e1 = box[1] - box[0], box[2] - box[1]
        u = e0 / np.linalg.norm(e0) if np.linalg.norm(e0) >= np.linalg.norm(e1) else e1 / np.linalg.norm(e1)
        v = np.array([-u[1], u[0]], dtype=np.float32)
        c_vec = np.array([cx, cy], dtype=np.float32)
        for g in partials:
            if g['merged']:
                continue
            if abs(g['cx'] - cx) > 330 or abs(g['cy'] - cy) > 330:
                continue
            if np.abs((g['pts'] - c_vec) @ v).max() > 17.2:
                continue
            all_pts = np.vstack([cur_pts, g['pts']])
            (_, _), (uw, uh), _ = cv2.minAreaRect(all_pts)
            if min(uw, uh) <= 33.2 and max(uw, uh) <= 321.0:
                cur_pts = all_pts
                g['merged'] = True
                changed = True
    (cx, cy), (rw, rh), ang = cv2.minAreaRect(cur_pts)
    merged_partials.append({'cx': cx, 'cy': cy, 'short': min(rw, rh), 'long': max(rw, rh), 'rw': rw, 'rh': rh, 'ang': ang, 'pts': cur_pts})

all_pieces = intact + merged_partials

# Check any pieces where |cx - (floor(cx)+0.5)| > 0.08 or |cy - (floor(cy)+0.5)| > 0.08
off_center = [p for p in all_pieces if abs((p['cx'] % 1.0) - 0.5) > 0.08 or abs((p['cy'] % 1.0) - 0.5) > 0.08]
print("Off-half-integer pieces count:", len(off_center))
for p in off_center[:15]:
    print(f"  short={p['short']:.2f}, long={p['long']:.2f}, center=({p['cx']:.2f},{p['cy']:.2f})")

# Extract all 1512 pieces!
# Let's extract a 36 x (L+4) patch (2px margin on all 4 sides) so col 2..33 is the 32px width and row 2..L+1 is the L height!
# AND let's compute the unmixed 32 x 320 (with bottom 8 rows zeroed/NaN for 312 pieces) patch!
N = len(all_pieces)
raw_crops = np.zeros((N, 320, 32, 3), dtype=np.uint8)
clean_crops = np.zeros((N, 320, 32, 3), dtype=np.float32)
is_bottom = np.zeros(N, dtype=bool)
meta = np.zeros((N, 5), dtype=np.float32) # cx, cy, ux, uy, L

img_f = img.astype(np.float32)
mask_f = piece_mask.astype(np.float32)

for idx, p in enumerate(all_pieces):
    L = 312 if p['long'] < 316.0 else 320
    is_bottom[idx] = (L == 312)
    cx, cy, rw, rh, ang = p['cx'], p['cy'], p['rw'], p['rh'], p['ang']
    box = cv2.boxPoints(((cx, cy), (rw, rh), ang))
    e0, e1 = box[1] - box[0], box[2] - box[1]
    if np.linalg.norm(e0) < np.linalg.norm(e1):
        u_short = e0 / np.linalg.norm(e0)
        u_long = e1 / np.linalg.norm(e1)
    else:
        u_long = e0 / np.linalg.norm(e0)
        u_short = e1 / np.linalg.norm(e1)
    if u_short[0]*u_long[1] - u_short[1]*u_long[0] < 0:
        u_short = -u_short

    # Refine cx, cy slightly if short/long had a 0.5px missing edge on one side?
    # Actually let's check pmask symmetry on 36 x (L+4) first and shift by subpixel centroid of pmask if needed!
    W_pad, H_pad = 36, L + 4
    tx0, ty0 = (W_pad - 1) * 0.5, (H_pad - 1) * 0.5
    M_inv = np.array([
        [u_short[0], u_long[0], cx - tx0*u_short[0] - ty0*u_long[0]],
        [u_short[1], u_long[1], cy - tx0*u_short[1] - ty0*u_long[1]]
    ], dtype=np.float32)
    
    patch = cv2.warpAffine(img_f, M_inv, (W_pad, H_pad), flags=cv2.INTER_LINEAR + cv2.WARP_INVERSE_MAP)
    pm = cv2.warpAffine(mask_f, M_inv, (W_pad, H_pad), flags=cv2.INTER_LINEAR + cv2.WARP_INVERSE_MAP)
    
    # Subpixel centering check using left edge vs right edge of pm:
    # Col 1+2 vs Col 33+34: for symmetric 32px centered in 36px, pm[:, 1]+pm[:, 2] == pm[:, 34]+pm[:, 33] == 1.0
    left_m = np.median(pm[10:-10, 1] + pm[10:-10, 2])
    right_m = np.median(pm[10:-10, 33] + pm[10:-10, 34])
    dx = 0.5 * (left_m - right_m) # if left has less mask, shift center right (+u_short) -> wait: if pm[:,2] is low, piece is shifted right, so cx should move +u_short!
    top_m = np.median(pm[1, 4:-4] + pm[2, 4:-4])
    bot_m = np.median(pm[H_pad-3, 4:-4] + pm[H_pad-2, 4:-4])
    dy = 0.5 * (top_m - bot_m)
    if abs(dx) > 0.03 or abs(dy) > 0.03:
        # Note: if left_m < right_m, piece is towards +tx (right), so move cx by -dx * u_short! Let's check sign:
        # Suppose piece is shifted to +tx: then pm at tx=33,34 is larger than at tx=1,2 -> left_m < right_m -> dx < 0 -> cx - dx*u_short moves cx towards +u_short! Correct!
        cx_new = cx - dx * u_short[0] - dy * u_long[0]
        cy_new = cy - dx * u_short[1] - dy * u_long[1]
        M_inv = np.array([
            [u_short[0], u_long[0], cx_new - tx0*u_short[0] - ty0*u_long[0]],
            [u_short[1], u_long[1], cy_new - tx0*u_short[1] - ty0*u_long[1]]
        ], dtype=np.float32)
        patch = cv2.warpAffine(img_f, M_inv, (W_pad, H_pad), flags=cv2.INTER_LINEAR + cv2.WARP_INVERSE_MAP)
        pm = cv2.warpAffine(mask_f, M_inv, (W_pad, H_pad), flags=cv2.INTER_LINEAR + cv2.WARP_INVERSE_MAP)
        cx, cy = cx_new, cy_new

    inner = patch[2:2+L, 2:34, :].copy()
    raw_crops[idx, :L, :, :] = np.clip(np.round(inner), 0, 255).astype(np.uint8)
    
    # Unmix ~12% wood on the 4 outer 1-pixel borders (col 0, col 31, row 0, row L-1) using adjacent wood pixels (col -2/0 of pad, i.e. pad col 0 & 35, pad row 0 & H_pad-1)!
    clean = inner.copy()
    # Left border (inner col 0 = pad col 2): wood reference is pad col 0, weight w = clamp(pm[2:2+L, 2], 0.75, 1.0)
    # Wait: for brown photo pieces pm might be 0 even inside piece! Instead of pm per pixel, notice the geometric coverage weight of col 0 is uniform along the entire edge!
    w_left = float(np.clip(np.median(pm[10:-10, 2]), 0.80, 0.98)) if np.median(pm[10:-10, 3]) > 0.8 else 0.88
    w_right = float(np.clip(np.median(pm[10:-10, 33]), 0.80, 0.98)) if np.median(pm[10:-10, 32]) > 0.8 else 0.88
    w_top = float(np.clip(np.median(pm[2, 4:-4]), 0.80, 0.98)) if np.median(pm[3, 4:-4]) > 0.8 else 0.88
    w_bot = float(np.clip(np.median(pm[H_pad-3, 4:-4]), 0.80, 0.98)) if np.median(pm[H_pad-4, 4:-4]) > 0.8 else 0.88

    wood_left = patch[2:2+L, 0, :]
    wood_right = patch[2:2+L, 35, :]
    clean[:, 0, :] = np.clip((clean[:, 0, :] - (1.0 - w_left) * wood_left) / w_left, 0, 255)
    clean[:, 31, :] = np.clip((clean[:, 31, :] - (1.0 - w_right) * wood_right) / w_right, 0, 255)
    
    wood_top = patch[0, 2:34, :]
    wood_bot = patch[H_pad-1, 2:34, :]
    clean[0, 1:-1, :] = np.clip((clean[0, 1:-1, :] - (1.0 - w_top) * wood_top[1:-1]) / w_top, 0, 255)
    clean[L-1, 1:-1, :] = np.clip((clean[L-1, 1:-1, :] - (1.0 - w_bot) * wood_bot[1:-1]) / w_bot, 0, 255)
    # Corners: just copy average of neighbor unmixed pixels or unmix with w_left*w_top
    w_tl = w_left * w_top
    clean[0, 0, :] = np.clip((inner[0, 0, :] - (1.0 - w_tl) * patch[0, 0, :]) / w_tl, 0, 255)
    w_tr = w_right * w_top
    clean[0, 31, :] = np.clip((inner[0, 31, :] - (1.0 - w_tr) * patch[0, 35, :]) / w_tr, 0, 255)
    w_bl = w_left * w_bot
    clean[L-1, 0, :] = np.clip((inner[L-1, 0, :] - (1.0 - w_bl) * patch[H_pad-1, 0, :]) / w_bl, 0, 255)
    w_br = w_right * w_bot
    clean[L-1, 31, :] = np.clip((inner[L-1, 31, :] - (1.0 - w_br) * patch[H_pad-1, 35, :]) / w_br, 0, 255)

    clean_crops[idx, :L, :, :] = clean
    meta[idx] = [cx, cy, u_short[0], u_short[1], L]

np.savez("pieces_extracted.npz",
         clean=np.round(clean_crops).astype(np.uint8),
         raw=raw_crops,
         is_bottom=is_bottom,
         meta=meta)
print("Saved pieces_extracted.npz! Checking clean border consistency:")
# Check diff between col 0 and col 1 BEFORE and AFTER unmixing!
d_raw = np.mean(np.abs(raw_crops[:100, 10:300, 0, :].astype(float) - raw_crops[:100, 10:300, 1, :].astype(float)))
d_clean = np.mean(np.abs(clean_crops[:100, 10:300, 0, :] - clean_crops[:100, 10:300, 1, :]))
print(f"Mean |col0 - col1| BEFORE unmix: {d_raw:.2f}, AFTER unmix: {d_clean:.2f}")
d_raw_r = np.mean(np.abs(raw_crops[:100, 10:300, 31, :].astype(float) - raw_crops[:100, 10:300, 30, :].astype(float)))
d_clean_r = np.mean(np.abs(clean_crops[:100, 10:300, 31, :] - clean_crops[:100, 10:300, 30, :]))
print(f"Mean |col31 - col30| BEFORE unmix: {d_raw_r:.2f}, AFTER unmix: {d_clean_r:.2f}")
