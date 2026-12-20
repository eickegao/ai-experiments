import numpy as np
import cv2
from scipy.ndimage import gaussian_filter1d
from scipy.optimize import linear_sum_assignment

data = np.load("pieces_extracted.npz")
clean = data["clean"].astype(np.float32)
raw = data["raw"].astype(np.float32)
is_bot = data["is_bottom"]

# 1. Extract 378 letter pieces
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

def score_ruled_lines(crop, L, ys):
    sub = crop[:L, 1:31, :]
    d = np.array([238.0, 248.0, 255.0]) - sub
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

def flip_piece(arr, L):
    out = arr.copy()
    out[:L] = arr[:L][::-1, ::-1]
    return out

blank_reg, blank_bot = [], []
rows_pieces = {r: [] for r in range(7)} # For r=1..6: oriented clean & raw crops + global idx; for r=0: unoriented

for idx in letter_idx:
    L = 312 if is_bot[idx] else 320
    sub = raw[idx, 1:L-1, 1:31, :]
    if (np.max(np.abs(sub - np.array([238.0, 248.0, 255.0])), axis=2) <= 3.5).all():
        (blank_bot if L == 312 else blank_reg).append(idx)
        continue
    if L == 312:
        s_up = score_ruled_lines(raw[idx], L, row_lines_up[6])
        s_fl = score_ruled_lines(raw[idx, :L][::-1, ::-1], L, row_lines_up[6])
        fl = (s_fl > s_up)
        rows_pieces[6].append((idx, fl))
    else:
        scores = []
        for r in range(1, 6):
            scores.append((score_ruled_lines(raw[idx], L, row_lines_up[r]), r, False))
            scores.append((score_ruled_lines(raw[idx, :L][::-1, ::-1], L, row_lines_up[r]), r, True))
        scores.sort(reverse=True)
        best_s, best_r, best_fl = scores[0]
        if best_s > 0.12:
            rows_pieces[best_r].append((idx, best_fl))
        else:
            rows_pieces[0].append((idx, None))

# Check in rows 1..6 if any pieces have ruled lines starting/ending partway across the 32px width!
for r in range(1, 7):
    L = 312 if r == 6 else 320
    ys = row_lines_up[r]
    left_cov, right_cov = [], []
    for k, (idx, fl) in enumerate(rows_pieces[r]):
        cr = flip_piece(raw[idx], L) if fl else raw[idx]
        # Check blue line presence on left 8 cols (1..8) vs right 8 cols (23..30)
        d_l = np.array([238.0, 248.0, 255.0]) - cr[:L, 1:9, :]
        d_r = np.array([238.0, 248.0, 255.0]) - cr[:L, 23:31, :]
        p_l = (d_l[:,:,2] > 6.0) & (d_l[:,:,1] > 3.0)
        p_r = (d_r[:,:,2] > 6.0) & (d_r[:,:,1] > 3.0)
        hl = np.mean([p_l[max(0,int(y-1)):min(L,int(y+2))].mean() for y in ys])
        hr = np.mean([p_r[max(0,int(y-1)):min(L,int(y+2))].mean() for y in ys])
        left_cov.append((hl, k, idx))
        right_cov.append((hr, k, idx))
    left_cov.sort()
    right_cov.sort()
    print(f"Row {r}: lowest left_rule_cov={left_cov[0][0]:.2f} (next {left_cov[1][0]:.2f}), lowest right_rule_cov={right_cov[0][0]:.2f} (next {right_cov[1][0]:.2f})")
