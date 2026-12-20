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

# Collect contour points for every CC with area >= 5 (to include tiny tip fragments of brown photo pieces!)
frags = []
for i in range(1, num_cc):
    area = stats[i, cv2.CC_STAT_AREA]
    if area < 5:
        continue
    x0 = stats[i, cv2.CC_STAT_LEFT]
    y0 = stats[i, cv2.CC_STAT_TOP]
    w0 = stats[i, cv2.CC_STAT_WIDTH]
    h0 = stats[i, cv2.CC_STAT_HEIGHT]
    sub = (labels[y0:y0+h0, x0:x0+w0] == i).astype(np.uint8)
    cnts, _ = cv2.findContours(sub, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    pts = np.vstack(cnts)[:, 0, :].astype(np.float32)
    pts[:, 0] += x0
    pts[:, 1] += y0
    (cx, cy), (rw, rh), ang = cv2.minAreaRect(pts)
    short_s, long_s = min(rw, rh), max(rw, rh)
    # Get unit vector along long axis from PCA or minAreaRect box
    box = cv2.boxPoints(((cx, cy), (rw, rh), ang))
    e0 = box[1] - box[0]
    e1 = box[2] - box[1]
    u = e0 / (np.linalg.norm(e0) + 1e-9) if np.linalg.norm(e0) >= np.linalg.norm(e1) else e1 / (np.linalg.norm(e1) + 1e-9)
    frags.append({
        'id': i, 'area': area, 'pts': pts, 'cx': cx, 'cy': cy,
        'short': short_s, 'long': long_s, 'u': u, 'merged': False
    })

# Sort frags by area descending so major fragments anchor the strip axis
frags.sort(key=lambda f: -f['area'])

pieces = []
for idx, f in enumerate(frags):
    if f['merged']:
        continue
    if f['area'] < 400:
        # Leftover tiny fragment that wasn't absorbed yet
        continue
    f['merged'] = True
    cur_pts = f['pts']
    u = f['u']
    v = np.array([-u[1], u[0]], dtype=np.float32)
    center = np.array([f['cx'], f['cy']], dtype=np.float32)
    
    # Iteratively absorb compatible smaller fragments if cur long < 318
    changed = True
    while changed:
        changed = False
        (cx, cy), (rw, rh), ang = cv2.minAreaRect(cur_pts)
        short_s, long_s = min(rw, rh), max(rw, rh)
        if long_s > 318.5:
            break
        box = cv2.boxPoints(((cx, cy), (rw, rh), ang))
        e0, e1 = box[1] - box[0], box[2] - box[1]
        u = e0 / np.linalg.norm(e0) if np.linalg.norm(e0) >= np.linalg.norm(e1) else e1 / np.linalg.norm(e1)
        v = np.array([-u[1], u[0]], dtype=np.float32)
        c_vec = np.array([cx, cy], dtype=np.float32)
        
        for g in frags:
            if g['merged']:
                continue
            # Quick distance check
            if abs(g['cx'] - cx) > 330 or abs(g['cy'] - cy) > 330:
                continue
            # Check if union of cur_pts and g['pts'] fits inside a rectangle of width <= 33.8 and length <= 322.5
            # Fast check using projection onto u, v:
            rel = g['pts'] - c_vec
            pv = np.abs(rel @ v)
            if pv.max() > 17.5:
                continue
            all_pts = np.vstack([cur_pts, g['pts']])
            (_, _), (uw, uh), _ = cv2.minAreaRect(all_pts)
            us, ul = min(uw, uh), max(uw, uh)
            if us <= 34.0 and ul <= 322.5:
                # Also make sure we aren't merging a nearby parallel separate piece! (us <= 34 guarantees lateral alignment!)
                # Wait: what if two separate pieces happen to be colinear end-to-end? A full piece has length >= 311, so 311+anything > 322.5!
                # What if g itself is a large fragment from a DIFFERENT colinear piece? Check g['long']: if long_s + g['long'] > 323, can't merge!
                cur_pts = all_pts
                g['merged'] = True
                changed = True

    (cx, cy), (rw, rh), ang = cv2.minAreaRect(cur_pts)
    pieces.append((cx, cy, min(rw, rh), max(rw, rh), rw, rh, ang, cur_pts))

print(f"Total merged pieces: {len(pieces)}")
unmerged = [f for f in frags if not f['merged'] and f['area'] >= 20]
print(f"Unmerged frags (area >= 20): {len(unmerged)}")
for u_f in unmerged:
    print(f"  unmerged area={u_f['area']} center=({u_f['cx']:.1f},{u_f['cy']:.1f}) size=({u_f['short']:.1f}x{u_f['long']:.1f})")

lengths = np.array([p[3] for p in pieces])
widths = np.array([p[2] for p in pieces])
print("Min/Max width:", widths.min(), widths.max())
print("Lengths < 310:", np.sort(lengths[lengths < 310]))
print("Lengths in [310, 315] count:", ((lengths >= 310) & (lengths <= 315)).sum())
print("Lengths > 315 count:", (lengths > 315).sum())
print("Histogram of rounded lengths:", sorted([(l, int((np.round(lengths)==l).sum())) for l in np.unique(np.round(lengths))]))
