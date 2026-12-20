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

print(f"Intact single-CC pieces: {len(intact)}, Partial CCs: {len(partials)}")

# Check fractional part of (cx, cy) on intact pieces!
cxs = np.array([p['cx'] - np.floor(p['cx']) for p in intact])
cys = np.array([p['cy'] - np.floor(p['cy']) for p in intact])
print("Intact cx frac quantiles [0, 0.01, 0.5, 0.99, 1]:", np.round(np.quantile(cxs, [0, 0.01, 0.5, 0.99, 1]), 4))
print("Intact cy frac quantiles [0, 0.01, 0.5, 0.99, 1]:", np.round(np.quantile(cys, [0, 0.01, 0.5, 0.99, 1]), 4))
print("Intact max |cx_frac - 0.5|:", np.max(np.abs(cxs - 0.5)), "max |cy_frac - 0.5|:", np.max(np.abs(cys - 0.5)))

# Merge ONLY partials among themselves!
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

print(f"Merged partial pieces: {len(merged_partials)}")
for mp in merged_partials:
    print(f"  merged: short={mp['short']:.2f}, long={mp['long']:.2f}, center=({mp['cx']:.2f},{mp['cy']:.2f})")

all_pieces = intact + merged_partials
print(f"Total pieces: {len(all_pieces)}")
is_bot = np.array([p['long'] < 316.0 for p in all_pieces])
print(f"Bottom (312): {is_bot.sum()}, Regular (320): {(~is_bot).sum()}")
