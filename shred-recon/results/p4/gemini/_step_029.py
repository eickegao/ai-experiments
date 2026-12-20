import numpy as np

data = np.load("pieces_extracted.npz")
clean = data["clean"]
raw = data["raw"]
is_bot = data["is_bottom"]

letter_idx = []
for i in range(len(raw)):
    L = 312 if is_bot[i] else 320
    sub = raw[i, 2:L-2, 2:30, :]
    if (np.max(np.abs(sub.astype(int) - np.array([238, 248, 255])), axis=2) <= 3).mean() > 0.15:
        letter_idx.append(i)
letter_idx = np.array(letter_idx)

# Detect exact blue ruled line BGR! Earlier we saw cream = [238, 248, 255] and clean ruled line (piece 32) = [237, 243.5, 245] or [222, 233, 243]?
# Let's check exact BGR of ruled lines on a piece with NO ink (mostly cream)!
cream_fracs = []
for idx in letter_idx:
    L = 312 if is_bot[idx] else 320
    sub = raw[idx, 2:L-2, 2:30, :]
    cf = (np.max(np.abs(sub.astype(int) - np.array([238, 248, 255])), axis=2) <= 3).mean()
    cream_fracs.append(cf)
order = np.argsort(cream_fracs)[::-1]

print("Cleanest 15 letter pieces (margin pieces with only ruled lines, no ink!):")
for k in range(15):
    idx = letter_idx[order[k]]
    L = 312 if is_bot[idx] else 320
    med_x = np.median(raw[idx, :L, 2:30, :].astype(float), axis=1) # (L, 3)
    # Diff from cream [238, 248, 255]
    diff = np.array([238.0, 248.0, 255.0]) - med_x
    # Find peaks of diff[:, 2] (R drop)
    ys = np.where(diff[2:L-2, 2] > 5.0)[0] + 2
    # Group contiguous ys into line centers
    centers = []
    if len(ys) > 0:
         splits = np.where(np.diff(ys) > 3)[0] + 1
         for grp in np.split(ys, splits):
             w = diff[grp, 2]
             c = np.sum(grp * w) / np.sum(w)
             centers.append(round(float(c), 2))
    print(f"  piece {idx:4d} (L={L}, cream={cream_fracs[order[k]]:.3f}): centers={centers}")
    if len(ys) > 0 and k == 0:
        for y in ys:
            print(f"    y={y}: BGR={np.round(med_x[y], 1)}")
