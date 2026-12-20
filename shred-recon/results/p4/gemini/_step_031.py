import numpy as np
import cv2
import json

data = np.load("pieces_extracted.npz")
clean = data["clean"].astype(np.float32) # (1512, 320, 32, 3)
raw = data["raw"].astype(np.float32)
is_bot = data["is_bottom"]

# 1. Get the 378 letter pieces
letter_idx = []
for i in range(len(raw)):
    L = 312 if is_bot[i] else 320
    sub = raw[i, 2:L-2, 2:30, :]
    cf = (np.max(np.abs(sub - np.array([238.0, 248.0, 255.0])), axis=2) <= 3.5).mean()
    if cf > 0.15:
        letter_idx.append(i)
letter_idx = np.array(letter_idx)
print("Total letter pieces:", len(letter_idx))

# Expected ruled line y-centers for rows 1..6 (upright vs flipped):
row_lines_up = {
    1: [0.5, 88.5, 176.5, 264.5],
    2: [32.5, 120.5, 208.5, 296.5],
    3: [64.5, 152.5, 240.5],
    4: [8.5, 96.5, 184.5, 272.5],
    5: [40.5, 128.5, 216.5, 304.5],
    6: [72.5]
}

# Check precise blue ruled line template!
# Notice a blue ruled line is ~2-3px tall where BGR ~ [222, 234, 244], i.e. cream - pixel ≈ [16, 14, 11] (subtle uniform drop across x, whereas ink is dark < 160!).
# So if we mask out dark ink pixels (where brightness < 205) and measure how many pixels at row y have BGR close to ruled-line blue:
# Specifically, ruled line pixel has B in [210, 236], G in [222, 243], R in [232, 249], and R - B in [12, 26] (close to cream's R-B=17, slightly bluer!).
def score_ruled_lines(crop, L, ys):
    # crop: (L, 32, 3) raw
    sub = crop[:L, 2:30, :]
    # Ruled line indicator per pixel: not dark ink (min channel > 195), and noticeably darker than cream [238,248,255]:
    d_cream = np.array([238.0, 248.0, 255.0]) - sub
    # On ruled line, d_cream is around [15, 14, 11] (between 4 and 35 on all channels)
    is_rule_px = (d_cream[:,:,0] > 3.5) & (d_cream[:,:,1] > 3.5) & (d_cream[:,:,2] > 4.5) & \
                 (d_cream[:,:,0] < 38) & (d_cream[:,:,1] < 38) & (d_cream[:,:,2] < 38) & \
                 (np.abs(d_cream[:,:,2] - d_cream[:,:,0]) < 12)
    row_frac = is_rule_px.mean(axis=1) # (L,)
    # Sum row_frac within +/- 1.5 px of each expected y, minus background outside expected ys!
    mask_exp = np.zeros(L, dtype=bool)
    sig = 0.0
    for y in ys:
        y0 = max(0, int(np.floor(y - 1.6)))
        y1 = min(L, int(np.ceil(y + 1.6)) + 1)
        mask_exp[y0:y1] = True
        sig += row_frac[y0:y1].sum()
    bg = row_frac[~mask_exp].mean() if (~mask_exp).any() else 0.0
    return sig / len(ys) - 3.0 * bg

# Classify all 378 letter pieces!
blank_reg = []
blank_bot = []
assigned = {r: [] for r in range(7)} # list of (piece_idx, flip_bool, score)

for idx in letter_idx:
    L = 312 if is_bot[idx] else 320
    sub = raw[idx, 1:L-1, 1:31, :]
    is_blank = (np.max(np.abs(sub - np.array([238.0, 248.0, 255.0])), axis=2) <= 3.5).all()
    if is_blank:
        if L == 312:
            blank_bot.append(idx)
        else:
            blank_reg.append(idx)
        continue
    
    if L == 312:
        s_up = score_ruled_lines(raw[idx], L, row_lines_up[6])
        s_fl = score_ruled_lines(raw[idx, :L][::-1, ::-1], L, row_lines_up[6])
        if max(s_up, s_fl) > 0.08:
            assigned[6].append((idx, s_fl > s_up, max(s_up, s_fl)))
        else:
            # Has ink or wax seal in Row 6 without visible ruled line?
            assigned[6].append((idx, None, 0.0))
    else:
        best_r, best_fl, best_s = 0, None, -1e9
        for r in range(1, 6):
            s_up = score_ruled_lines(raw[idx], L, row_lines_up[r])
            s_fl = score_ruled_lines(raw[idx, :L][::-1, ::-1], L, row_lines_up[r])
            if s_up > best_s:
                best_r, best_fl, best_s = r, False, s_up
            if s_fl > best_s:
                best_r, best_fl, best_s = r, True, s_fl
        if best_s > 0.12:
            assigned[best_r].append((idx, best_fl, best_s))
        else:
            assigned[0].append((idx, None, best_s))

print(f"Blank regular: {len(blank_reg)}, Blank bottom: {len(blank_bot)}")
for r in range(7):
    n_tot = len(assigned[r])
    n_unk = sum(1 for x in assigned[r] if x[1] is None)
    min_s = min((x[2] for x in assigned[r] if x[1] is not None), default=0)
    print(f"  Row {r}: {n_tot:2d} non-blank pieces (orientation unknown: {n_unk}, min_rule_score: {min_s:.3f})")
