import numpy as np

data = np.load("pieces_extracted.npz")
clean = data["clean"]
raw = data["raw"]
is_bot = data["is_bottom"]

letter_idx = []
cream_fracs = []
for i in range(len(raw)):
    L = 312 if is_bot[i] else 320
    sub = raw[i, 2:L-2, 2:30, :]
    cf = (np.max(np.abs(sub.astype(int) - np.array([238, 248, 255])), axis=2) <= 3).mean()
    if cf > 0.15:
        letter_idx.append(i)
        cream_fracs.append(cf)
letter_idx = np.array(letter_idx)
cream_fracs = np.array(cream_fracs)

print("Pure blank cream (cf == 1.0):", (cream_fracs == 1.0).sum(),
      "regular:", ((cream_fracs == 1.0) & ~is_bot[letter_idx]).sum(),
      "bot:", ((cream_fracs == 1.0) & is_bot[letter_idx]).sum())
print("Nearly blank cream (0.94 <= cf < 1.0):", ((cream_fracs >= 0.94) & (cream_fracs < 1.0)).sum())

for idx in letter_idx[(cream_fracs >= 0.94) & (cream_fracs < 0.999)][:25]:
    L = 312 if is_bot[idx] else 320
    med_x = np.median(raw[idx, :L, 2:30, :].astype(float), axis=1)
    diff = np.array([238.0, 248.0, 255.0]) - med_x
    ys = np.where(diff[1:L-1, 2] > 5.0)[0] + 1
    centers = []
    if len(ys) > 0:
         splits = np.where(np.diff(ys) > 3)[0] + 1
         for grp in np.split(ys, splits):
             w = diff[grp, 2]
             centers.append(round(float(np.sum(grp * w) / np.sum(w)), 2))
    # Also check vertical red margin line (across y)!
    med_y = np.median(raw[idx, 2:L-2, :, :].astype(float), axis=0) # (32, 3)
    v_xs = np.where((248.0 - med_y[:, 1]) > 8.0)[0]
    print(f"  piece {idx:4d} (L={L}): h_lines={centers}, v_cols={v_xs.tolist()}")
