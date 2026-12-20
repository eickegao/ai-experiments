import numpy as np
import cv2
from scipy.optimize import linear_sum_assignment

data = np.load("pieces_extracted.npz")
raw = data["raw"].astype(np.float32)
clean = data["clean"].astype(np.float32)
is_bot = data["is_bottom"]

def flip_p(arr, L):
    out = arr.copy()
    out[:L] = arr[:L][::-1, ::-1]
    return out

inv_hdr_cols = np.array([[10, 214, 255], [121, 78, 31], [246, 238, 232]], dtype=np.float32)

# 1) Find Row 0 photo pieces (L=320, one half pure white across all x, other half non-white photo, NOT solid navy/yellow!)
ph_r0 = [] # (idx, flip)
ph_solid = [] # idx (190 pieces of rows 1..5!)
ph_r6 = [] # (idx, flip)

for i in range(len(raw)):
    L = 312 if is_bot[i] else 320
    sub = raw[i, 2:L-2, 2:30, :]
    if (np.max(np.abs(sub - np.array([238.0, 248.0, 255.0])), axis=2) <= 3.5).mean() > 0.15:
        continue # letter
    if raw[i, 1:L-1, 1:31].min() >= 250 and (np.max(255 - raw[i, 1:L-1, 1:31], axis=2) > 5).mean() == 0:
        continue # blank

    d_ih = np.min(np.max(np.abs(sub[:, :, None, :] - inv_hdr_cols[None, None, :, :]), axis=3), axis=2)
    ih_frac = (d_ih < 16.0).mean()

    row_w = (np.max(255.0 - raw[i, :L, 2:30, :], axis=2) <= 5.0).mean(axis=1) # (L,)

    if L == 312:
        # Photo Row 6 has non-white photo strip + shadow right at y=0..12 (or y=300..311 if flipped) and white below it!
        # Whereas Invoice Row 6 has horizontal navy line (row_med near [121,78,31]) around y=116 or 195!
        rmed = np.median(sub, axis=1)
        has_navy_bar = (np.max(np.abs(rmed - np.array([121.0, 78.0, 31.0])), axis=1) < 25.0).any()
        if has_navy_bar:
            continue
        # Check if y=0..6 is photo/shadow (row_w[:5].mean() < 0.3 and row_w[-30:].mean() > 0.95)
        if row_w[:6].mean() < 0.5 and row_w[-25:].mean() > 0.90:
            # Make sure it's not Doodle bottom! On Photo Row 6, y=0..5 has photographic texture or drop shadow (smooth grey 215..248 across x)!
            # Check doodle bottom: doodle has bright marker strokes, not full-width photo edge at y=0..6!
            if row_w[:4].mean() < 0.15:
                ph_r6.append((i, False))
        elif row_w[-6:].mean() < 0.5 and row_w[:25].mean() > 0.90:
            if row_w[-4:].mean() < 0.15:
                ph_r6.append((i, True))
    else:
        wf = row_w[2:-2].mean()
        if wf < 0.05 and ih_frac < 0.45:
            ph_solid.append(i)
        elif ih_frac < 0.35:
            # Check Row 0 top of photo: pure white for >= 100 rows on one end, and 0% white for >= 80 rows on the other end!
            if row_w[:100].mean() > 0.97 and row_w[-80:].mean() < 0.05:
                ph_r0.append((i, False))
            elif row_w[-100].mean() > 0.97 and row_w[:80].mean() < 0.05:
                ph_r0.append((i, True))

print(f"Photo Row 0: {len(ph_r0)}, Photo Solid (Rows 1..5): {len(ph_solid)}, Photo Row 6: {len(ph_r6)}")
if len(ph_r0) > 0:
    # Check exact y where photo starts in Row 0!
    starts = []
    for idx, fl in ph_r0:
        cr = flip_p(raw[idx], 320) if fl else raw[idx]
        rw = (np.max(255.0 - cr[:, 2:30, :], axis=2) <= 5.0).mean(axis=1)
        starts.append(int(np.where(rw < 0.5)[0][0]))
    print("Row 0 photo y_start distribution:", sorted(set(starts)), "median:", np.median(starts))
