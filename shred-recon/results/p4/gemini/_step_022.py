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

frags = []
for i in range(1, num_cc):
    area = stats[i, cv2.CC_STAT_AREA]
    if area < 3:
        continue
    x0, y0, w0, h0 = stats[i, :4]
    sub = (labels[y0:y0+h0, x0:x0+w0] == i).astype(np.uint8)
    cnts, _ = cv2.findContours(sub, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    pts = np.vstack(cnts)[:, 0, :].astype(np.float32)
    pts[:, 0] += x0
    pts[:, 1] += y0
    (cx, cy), (rw, rh), ang = cv2.minAreaRect(pts)
    frags.append({
        'id': i, 'area': area, 'pts': pts, 'cx': cx, 'cy': cy,
        'short': min(rw, rh), 'long': max(rw, rh), 'merged': False
    })

frags.sort(key=lambda f: -f['area'])

pieces = []
for f in frags:
    if f['merged'] or f['area'] < 400:
        continue
    f['merged'] = True
    cur_pts = f['pts']
    
    changed = True
    while changed:
        changed = False
        (cx, cy), (rw, rh), ang = cv2.minAreaRect(cur_pts)
        short_s, long_s = min(rw, rh), max(rw, rh)
        if long_s > 319.8 and short_s > 31.8:
            break
        box = cv2.boxPoints(((cx, cy), (rw, rh), ang))
        e0, e1 = box[1] - box[0], box[2] - box[1]
        u = e0 / np.linalg.norm(e0) if np.linalg.norm(e0) >= np.linalg.norm(e1) else e1 / np.linalg.norm(e1)
        v = np.array([-u[1], u[0]], dtype=np.float32)
        c_vec = np.array([cx, cy], dtype=np.float32)
        
        for g in frags:
            if g['merged']:
                continue
            if abs(g['cx'] - cx) > 330 or abs(g['cy'] - cy) > 330:
                continue
            rel = g['pts'] - c_vec
            if np.abs(rel @ v).max() > 17.5:
                continue
            all_pts = np.vstack([cur_pts, g['pts']])
            (_, _), (uw, uh), _ = cv2.minAreaRect(all_pts)
            if min(uw, uh) <= 34.2 and max(uw, uh) <= 322.0:
                cur_pts = all_pts
                g['merged'] = True
                changed = True

    (cx, cy), (rw, rh), ang = cv2.minAreaRect(cur_pts)
    pieces.append({'cx': cx, 'cy': cy, 'short': min(rw, rh), 'long': max(rw, rh), 'rw': rw, 'rh': rh, 'ang': ang, 'pts': cur_pts})

print("Pieces count:", len(pieces))
unmerged_big = [f for f in frags if not f['merged'] and f['area'] >= 15]
print("Remaining unmerged >= 15:", len(unmerged_big))

shorts = np.array([p['short'] for p in pieces])
longs = np.array([p['long'] for p in pieces])
is_bot = longs < 316.0
print("Bottom count:", is_bot.sum(), "Regular count:", (~is_bot).sum())
print("Regular longs quantiles [0, 0.01, 0.05, 0.5, 0.95, 0.99, 1]:", np.round(np.quantile(longs[~is_bot], [0, 0.01, 0.05, 0.5, 0.95, 0.99, 1]), 3))
print("Bottom longs quantiles [0, 0.01, 0.05, 0.5, 0.95, 0.99, 1]:", np.round(np.quantile(longs[is_bot], [0, 0.01, 0.05, 0.5, 0.95, 0.99, 1]), 3))
print("Shorts quantiles [0, 0.01, 0.05, 0.5, 0.95, 0.99, 1]:", np.round(np.quantile(shorts, [0, 0.01, 0.05, 0.5, 0.95, 0.99, 1]), 3))

# Check outliers where |long - target| > 0.8 or |short - 32.0| > 0.8
outliers = [i for i, p in enumerate(pieces) if abs(p['short'] - 32.0) > 0.8 or abs(p['long'] - (312.0 if p['long']<316 else 320.0)) > 0.8]
print("Outliers (>0.8px off):", len(outliers))
for idx in outliers[:20]:
    p = pieces[idx]
    print(f"  idx={idx}: short={p['short']:.2f}, long={p['long']:.2f}, center=({p['cx']:.2f},{p['cy']:.2f}), ang={p['ang']:.2f}")
