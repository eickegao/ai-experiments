import numpy as np

data = np.load("pieces_extracted.npz")
raw = data["raw"].astype(np.float32)
is_bot = data["is_bottom"]

letter_idx = []
for i in range(len(raw)):
    L = 312 if is_bot[i] else 320
    sub = raw[i, 2:L-2, 2:30, :]
    cf = (np.max(np.abs(sub - np.array([238.0, 248.0, 255.0])), axis=2) <= 3.5).mean()
    if cf > 0.15:
        letter_idx.append(i)
letter_idx = np.array(letter_idx)

row_lines_up = {
    1: [0.5, 88.5, 176.5, 264.5],
    2: [32.5, 120.5, 208.5, 296.5],
    3: [64.5, 152.5, 240.5],
    4: [8.5, 96.5, 184.5, 272.5],
    5: [40.5, 128.5, 216.5, 304.5],
    6: [72.5]
}

# First print exact BGR profile around y=78.5 of piece 32 so we see the exact ruled line BGR!
med32 = np.median(raw[32, 75:83, 2:30, :], axis=1)
for dy, bgr in enumerate(med32, 75):
    print(f"piece 32 y={dy}: BGR={np.round(bgr, 2)}, d_cream={np.round(np.array([238,248,255])-bgr, 2)}")

def score_ruled_lines(crop, L, ys):
    sub = crop[:L, 1:31, :]
    d = np.array([238.0, 248.0, 255.0]) - sub
    # Blue ruled line: d_R in [6, 40], d_G in [3, 35], d_B in [-2, 30], not dark ink (sub.min > 185)
    is_rule_px = (sub.min(axis=2) > 185) & (d[:,:,2] > 6.0) & (d[:,:,1] > 3.0) & (d[:,:,2] >= d[:,:,0] + 2.0)
    row_frac = is_rule_px.mean(axis=1)
    mask_exp = np.zeros(L, dtype=bool)
    hits = []
    for y in ys:
        y0 = max(0, int(np.floor(y - 1.6)))
        y1 = min(L, int(np.ceil(y + 1.6)) + 1)
        mask_exp[y0:y1] = True
        hits.append(row_frac[y0:y1].max())
    bg = row_frac[~mask_exp].mean() if (~mask_exp).any() else 0.0
    return float(np.mean(hits) - 2.0 * bg)

blank_reg, blank_bot = [], []
assigned = {r: [] for r in range(7)}

for idx in letter_idx:
    L = 312 if is_bot[idx] else 320
    sub = raw[idx, 1:L-1, 1:31, :]
    if (np.max(np.abs(sub - np.array([238.0, 248.0, 255.0])), axis=2) <= 3.5).all():
        (blank_bot if L == 312 else blank_reg).append(idx)
        continue
    if L == 312:
        s_up = score_ruled_lines(raw[idx], L, row_lines_up[6])
        s_fl = score_ruled_lines(raw[idx, :L][::-1, ::-1], L, row_lines_up[6])
        assigned[6].append((idx, s_fl > s_up if max(s_up, s_fl) > 0.05 else None, max(s_up, s_fl), abs(s_up - s_fl)))
    else:
        scores = []
        for r in range(1, 6):
            scores.append((score_ruled_lines(raw[idx], L, row_lines_up[r]), r, False))
            scores.append((score_ruled_lines(raw[idx, :L][::-1, ::-1], L, row_lines_up[r]), r, True))
        scores.sort(reverse=True)
        best_s, best_r, best_fl = scores[0]
        second_s = scores[1][0]
        if best_s > 0.12:
            assigned[best_r].append((idx, best_fl, best_s, best_s - second_s))
        else:
            assigned[0].append((idx, None, best_s, 0.0))

print(f"\nBlank regular: {len(blank_reg)}, Blank bottom: {len(blank_bot)}")
for r in range(7):
    n_tot = len(assigned[r])
    n_unk = sum(1 for x in assigned[r] if x[1] is None)
    min_margin = min((x[3] for x in assigned[r] if x[1] is not None), default=0)
    print(f"  Row {r}: {n_tot:2d} non-blank pieces (unk_orient: {n_unk}, min_margin_over_2nd: {min_margin:.3f})")
