import cv2
import numpy as np

img = cv2.imread("tray.png")
B = img[:,:,0].astype(np.float32)
G = img[:,:,1].astype(np.float32)
R = img[:,:,2].astype(np.float32)
d1, d2 = G - B, R - G
alpha = (d1 + d2) / 98.0
line_err = np.abs(50.0 * d1 - 48.0 * d2) / 69.3108938
B_norm = B / np.maximum(alpha, 0.1)
wood_or_shadow = (line_err < 1.6) & (alpha > 0.55) & (alpha < 1.02) & (B_norm > 25.0) & (B_norm < 150.0)
piece_mask = (~wood_or_shadow).astype(np.uint8)

# Pick 5 clean white pieces at different angles and inspect their mask area, minAreaRect, PCA angle, and edge profile!
num_cc, labels, stats, _ = cv2.connectedComponentsWithStats(piece_mask, connectivity=8)
count = 0
for i in range(1, num_cc):
    area = stats[i, cv2.CC_STAT_AREA]
    if 10150 < area < 10350:
        x0, y0, w0, h0 = stats[i, :4]
        sub_m = (labels[y0:y0+h0, x0:x0+w0] == i).astype(np.uint8)
        cnts, _ = cv2.findContours(sub_m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        pts = np.vstack(cnts)[:, 0, :].astype(np.float32) + np.array([x0, y0], dtype=np.float32)
        (cx, cy), (rw, rh), ang = cv2.minAreaRect(pts)
        # Note: in OpenCV, minAreaRect connects pixel centers, so true outer width is rw+1? Wait: let's check!
        print(f"CC {i}: area={area}, rw={rw:.3f}, rh={rh:.3f}, ang={ang:.3f}, center=({cx:.2f},{cy:.2f})")
        
        # Warp using minAreaRect center & angle to 36 x 324 (2px margin around 32 x 320) to inspect the exact boundary!
        long_axis_angle = ang if rh >= rw else ang + 90.0
        # Build rotation matrix mapping (cx, cy) -> (18 - 0.5, 162 - 0.5) = (17.5, 161.5)
        theta = np.deg2rad(long_axis_angle)
        # Wait: let's check OpenCV minAreaRect angle convention explicitly using boxPoints!
        box = cv2.boxPoints(((cx, cy), (rw, rh), ang))
        # Find short edge vector (length ~32) and long edge vector (length ~320)
        e0 = box[1] - box[0]
        e1 = box[2] - box[1]
        if np.linalg.norm(e0) < np.linalg.norm(e1):
            u_short = e0 / np.linalg.norm(e0)
            u_long = e1 / np.linalg.norm(e1)
        else:
            u_long = e0 / np.linalg.norm(e0)
            u_short = e1 / np.linalg.norm(e1)
        # Ensure right-handed frame: det([u_short, u_long]) > 0
        if u_short[0]*u_long[1] - u_short[1]*u_long[0] < 0:
            u_short = -u_short
        
        # Map target coords (tx, ty) in [0..35] x [0..323], center at (17.5, 161.5):
        # src = center + (tx - 17.5)*u_short + (ty - 161.5)*u_long
        M_inv = np.array([
            [u_short[0], u_long[0], cx - 17.5*u_short[0] - 161.5*u_long[0]],
            [u_short[1], u_long[1], cy - 17.5*u_short[1] - 161.5*u_long[1]]
        ], dtype=np.float32)
        patch = cv2.warpAffine(img, M_inv, (36, 324), flags=cv2.INTER_LINEAR + cv2.WARP_INVERSE_MAP)
        pmask = cv2.warpAffine(piece_mask.astype(np.float32), M_inv, (36, 324), flags=cv2.INTER_LINEAR + cv2.WARP_INVERSE_MAP)
        print("  col profile of pmask (cols 0..5 and 30..35):", np.round(pmask[20:-20, :6].mean(axis=0), 3), np.round(pmask[20:-20, 30:].mean(axis=0), 3))
        print("  row profile of pmask (rows 0..4 and 320..323):", np.round(pmask[:5, 5:-5].mean(axis=1), 3), np.round(pmask[319:, 5:-5].mean(axis=1), 3))
        print("  col BGR mean (cols 1..4):", np.round(patch[50:-50, 1:5].mean(axis=(0)), 1))
        count += 1
        if count >= 5:
            break
