import numpy as np

data = np.load("pieces_extracted.npz")
clean = data["clean"]
raw = data["raw"]
is_bot = data["is_bottom"]

# Filter 378 letter pieces
letter_idx = []
for i in range(len(raw)):
    L = 312 if is_bot[i] else 320
    sub = raw[i, 2:L-2, 2:30, :]
    if (np.max(np.abs(sub.astype(int) - np.array([238, 248, 255])), axis=2) <= 3).mean() > 0.15:
        letter_idx.append(i)
letter_idx = np.array(letter_idx)
print("Letter count:", len(letter_idx))

# Inspect one bottom letter piece and a few regular letter pieces to find the exact color & y-positions of ruled lines!
for k in range(10):
    idx = letter_idx[k]
    L = 312 if is_bot[idx] else 320
    # Ruled lines span horizontally across x=2..29; cream is BGR=(238, 248, 255).
    # Subtract cream per row (median across x=2..29 so ink strokes only affect a few x, or look at color where R drops more than B!)
    med_x = np.median(raw[idx, :L, 2:30, :].astype(float), axis=1) # (L, 3)
    # Blue ruled line has R < 245 while B stays high (~235..245), i.e., (255 - R) - (238 - B) > 5!
    rule_sig = (255.0 - med_x[:, 2])
    ys = np.where(rule_sig > 8.0)[0]
    print(f"piece {idx} (L={L}): rule ys = {ys[:25]} (count={len(ys)})")
    if len(ys) > 0:
        print("   sample BGR at first rule y:", np.round(med_x[ys[0]], 1))
