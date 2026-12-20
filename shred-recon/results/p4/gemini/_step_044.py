import numpy as np

data = np.load("pieces_extracted.npz")
raw = data["raw"].astype(np.float32)
is_bot = data["is_bottom"]
inv_hdr_cols = np.array([[10, 214, 255], [121, 78, 31], [246, 238, 232]], dtype=np.float32)
doodle_palette = np.array([
    [2, 181, 254], [141, 156, 40], [253, 134, 57], [236, 56, 130],
    [82, 69, 38], [69, 56, 230], [96, 162, 245], [5, 85, 250],
], dtype=np.float32)

# Find all pieces with ANY photographic band (full-width non-white, non-invoice, non-doodle, non-letter for >= 5 rows!)
partial_photo = []
for i in range(len(raw)):
    L = 312 if is_bot[i] else 320
    sub = raw[i, 2:L-2, 2:30, :]
    if (np.max(np.abs(sub - np.array([238.0, 248.0, 255.0])), axis=2) <= 3.5).mean() > 0.15: continue
    d_ih = np.min(np.max(np.abs(sub[:, :, None, :] - inv_hdr_cols[None, None, :, :]), axis=3), axis=2)
    if (d_ih < 16.0).mean() > 0.20: continue
    rmed = np.median(sub, axis=1)
    if (np.max(np.abs(rmed - np.array([121.0, 78.0, 31.0])), axis=1) < 25.0).any(): continue
    
    row_w = (np.max(255.0 - raw[i, :L, 2:30, :], axis=2) <= 5.0).mean(axis=1)
    n_nonw_rows = (row_w < 0.05).sum()
    n_w_rows = (row_w > 0.95).sum()
    if n_nonw_rows >= 4 and n_w_rows >= 10:
        # Also exclude doodle (where a thick horizontal marker stroke might have 8 rows of row_w < 0.05)
        nw = sub[np.max(255.0 - sub, axis=2) > 7.0]
        d_dood = np.min(np.max(np.abs(nw[:, None, :] - doodle_palette[None, :, :]), axis=2), axis=1)
        if (d_dood < 10.0).mean() > 0.40: continue
        partial_photo.append((i, L, int(n_nonw_rows), int(n_w_rows)))

print(f"Partial photo pieces (some full-bleed photo rows + some pure white rows): {len(partial_photo)}")
from collections import Counter
print("Histogram of (L, round(n_nonw_rows, -1)):", Counter((x[1], int(round(x[2]/10.0)*10)) for x in partial_photo).most_common(15))
for x in partial_photo[:15]:
    print(" ", x)
