import time
t0 = time.time()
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
doodle_palette = np.array([
    [2, 181, 254], [141, 156, 40], [253, 134, 57], [236, 56, 130],
    [82, 69, 38], [69, 56, 230], [96, 162, 245], [5, 85, 250],
], dtype=np.float32)

ph_r0, ph_solid, ph_r6 = [], [], []
is_letter = np.zeros(len(raw), dtype=bool)
is_blank = np.zeros(len(raw), dtype=bool)

for i in range(len(raw)):
    L = 312 if is_bot[i] else 320
    sub = raw[i, 2:L-2:2, 2:30:2, :]
    if (np.max(np.abs(sub - np.array([238.0, 248.0, 255.0])), axis=2) <= 3.5).mean() > 0.15:
        is_letter[i] = True; continue
    if raw[i, 1:L-1, 1:31].min() >= 250 and (np.max(255 - raw[i, 1:L-1, 1:31], axis=2) > 5).mean() == 0:
        is_blank[i] = True; continue

    d_ih = np.min(np.max(np.abs(sub[:, :, None, :] - inv_hdr_cols[None, None, :, :]), axis=3), axis=2)
    ih_frac = (d_ih < 16.0).mean()
    rmed = np.median(raw[i, 2:L-2, 2:30, :], axis=1)
    if (np.max(np.abs(rmed - np.array([121.0, 78.0, 31.0])), axis=1) < 25.0).any():
        continue

    row_w = (np.max(255.0 - raw[i, :L, 2:30, :], axis=2) <= 5.0).mean(axis=1)
    if L == 312:
        if row_w[:4].mean() < 0.15 and row_w[25:55].mean() > 0.90 and row_w[-15:].mean() > 0.90:
            ph_r6.append((i, False))
        elif row_w[-4:].mean() < 0.15 and row_w[-55:-25].mean() > 0.90 and row_w[:15].mean() > 0.90:
            ph_r6.append((i, True))
    else:
        wf = row_w[2:-2].mean()
        if wf < 0.05 and ih_frac < 0.45:
            ph_solid.append(i)
        elif ih_frac < 0.30:
            if row_w[:85].mean() > 0.95 and row_w[110:].mean() < 0.08:
                ph_r0.append((i, False))
            elif row_w[-85:].mean() > 0.95 and row_w[:-110].mean() < 0.08:
                ph_r0.append((i, True))

print(f"[{time.time()-t0:.2f}s] Photo -> R0:{len(ph_r0)}, Solid:{len(ph_solid)}, R6:{len(ph_r6)}")

def fast_open_tsp(C):
    M = C.shape[0]
    in_d = [0]*M; out_d = [0]*M; nxt = {}; prv = {}
    head = list(range(M)); tail = list(range(M))
    rmin = C.min(axis=1); cmin = C.min(axis=0)
    edges = [(float(C[u, v] - 0.25*(rmin[u] + cmin[v])), u, v) for u in range(M) for v in range(M) if u != v]
    edges.sort()
    cnt = 0
    for _, u, v in edges:
        if out_d[u] or in_d[v] or head[u] == v: continue
        out_d[u] = 1; in_d[v] = 1; nxt[u] = v; prv[v] = u
        hu, tv = head[u], tail[v]
        x = v
        while x in nxt: head[x] = hu; x = nxt[x]
        head[x] = hu
        x = u
        while x in prv: tail[x] = tv; x = prv[x]
        tail[x] = tv
        cnt += 1
        if cnt == M - 1: break
    start = [k for k in range(M) if in_d[k] == 0][0]
    seq = [start]
    while seq[-1] in nxt: seq.append(nxt[seq[-1]])
    for _ in range(8):
        moved = False
        for bsize in [1, 2, 3, 5, 8, 12]:
            for i in range(M - bsize + 1):
                blk = seq[i:i+bsize]
                rem = seq[:i] + seq[i+bsize:]
                base_c = sum(float(C[seq[k], seq[k+1]]) for k in range(M - 1))
                rem_c = sum(float(C[rem[k], rem[k+1]]) for k in range(len(rem) - 1))
                blk_c = sum(float(C[blk[k], blk[k+1]]) for k in range(bsize - 1))
                best_j = -1; best_nc = base_c - 0.05
                for j in range(len(rem) + 1):
                    nc = rem_c + blk_c
                    if 0 < j < len(rem): nc -= float(C[rem[j-1], rem[j]])
                    if j > 0: nc += float(C[rem[j-1], blk[0]])
                    if j < len(rem): nc += float(C[blk[-1], rem[j]])
                    if nc < best_nc:
                        best_nc = nc; best_j = j
                if best_j != -1:
                    seq = rem[:best_j] + blk + rem[best_j:]
                    moved = True; break
            if moved: break
        if not moved: break
    return seq

M0 = len(ph_r0)
crops0 = np.array([flip_p(clean[idx], 320) if fl else clean[idx] for idx, fl in ph_r0])
R0_e = np.clip(1.25 * crops0[:, 96:, 31, :] - 0.25 * crops0[:, 96:, 30, :], 0, 255)
L0_e = np.clip(1.25 * crops0[:, 96:, 0, :] - 0.25 * crops0[:, 96:, 1, :], 0, 255)
C0 = np.abs(R0_e[:, None] - L0_e[None, :]).mean(axis=(2, 3))
np.fill_diagonal(C0, 1e9)
seq0 = fast_open_tsp(C0)

W_ph = M0
grid_ph_idx = np.full((7, W_ph), -1, dtype=int)
grid_ph_fl = np.zeros((7, W_ph), dtype=bool)
for c, k in enumerate(seq0):
    grid_ph_idx[0, c], grid_ph_fl[0, c] = ph_r0[k]

avail = list(ph_solid)
for r in range(1, 6):
    prev_bot = np.array([
        np.clip(1.25*(flip_p(clean[grid_ph_idx[r-1,c]],320) if grid_ph_fl[r-1,c] else clean[grid_ph_idx[r-1,c]])[319]
                - 0.25*(flip_p(clean[grid_ph_idx[r-1,c]],320) if grid_ph_fl[r-1,c] else clean[grid_ph_idx[r-1,c]])[318], 0, 255)
        for c in range(W_ph)
    ])
    Na = len(avail)
    c_up = clean[avail, :320]
    c_fl = c_up[:, ::-1, ::-1, :]
    t0 = np.clip(1.25*c_up[:, 0] - 0.25*c_up[:, 1], 0, 255)
    t1 = np.clip(1.25*c_fl[:, 0] - 0.25*c_fl[:, 1], 0, 255)
    d0 = np.abs(prev_bot[:, None] - t0[None, :]).mean(axis=(2, 3))
    d1 = np.abs(prev_bot[:, None] - t1[None, :]).mean(axis=(2, 3))
    best_fl_mat = (d1 < d0)
    cost_mat = np.minimum(d0, d1)
    _, col_ind = linear_sum_assignment(cost_mat)
    for c in range(W_ph):
        j = col_ind[c]
        grid_ph_idx[r, c] = avail[j]
        grid_ph_fl[r, c] = bool(best_fl_mat[c, j])
    used = set(col_ind)
    avail = [avail[j] for j in range(Na) if j not in used]

# Row 6: solve jointly with TB from Row 5 AND LR across caption!
prev_bot5 = np.array([
    np.clip(1.25*(flip_p(clean[grid_ph_idx[5,c]],320) if grid_ph_fl[5,c] else clean[grid_ph_idx[5,c]])[319]
            - 0.25*(flip_p(clean[grid_ph_idx[5,c]],320) if grid_ph_fl[5,c] else clean[grid_ph_idx[5,c]])[318], 0, 255)
    for c in range(W_ph)
])
crops6 = np.array([flip_p(clean[idx], 312) if fl else clean[idx] for idx, fl in ph_r6])
t6 = np.clip(1.25*crops6[:, 0] - 0.25*crops6[:, 1], 0, 255)
C6_tb = np.abs(prev_bot5[:, None] - t6[None, :]).mean(axis=(2, 3))
r_i, c_i = linear_sum_assignment(C6_tb)
for c, k in zip(r_i, c_i):
    grid_ph_idx[6, c], grid_ph_fl[6, c] = ph_r6[k]

# Refine Row 6 pairwise swaps using TB + LR (so caption letters align perfectly even if photo bottom border is dark/flat!)
crops6_cur = [flip_p(clean[grid_ph_idx[6,c]], 312) if grid_ph_fl[6,c] else clean[grid_ph_idx[6,c]] for c in range(W_ph)]
def r6_total_cost(ord_k):
    tot = 0.0
    for c in range(W_ph):
        tot += float(C6_tb[c, ord_k[c]])
        if c + 1 < W_ph:
            tot += 1.5 * float(np.abs(crops6[ord_k[c], :312, 31] - crops6[ord_k[c+1], :312, 0]).mean())
    return tot

ord6 = list(c_i)
for _ in range(6):
    changed = False
    base = r6_total_cost(ord6)
    for a in range(W_ph):
        for b in range(a+1, W_ph):
            ord6[a], ord6[b] = ord6[b], ord6[a]
            nc = r6_total_cost(ord6)
            if nc < base - 0.05:
                base = nc; changed = True
            else:
                ord6[a], ord6[b] = ord6[b], ord6[a]
    if not changed: break
for c in range(W_ph):
    grid_ph_idx[6, c], grid_ph_fl[6, c] = ph_r6[ord6[c]]

page3 = np.full((2232, 1728, 3), 255, dtype=np.uint8)
c_off = (54 - W_ph) // 2
for r in range(7):
    y0 = r * 320
    L = 312 if r == 6 else 320
    for c in range(W_ph):
        idx = grid_ph_idx[r, c]
        fl = grid_ph_fl[r, c]
        cr = flip_p(clean[idx], L) if fl else clean[idx]
        page3[y0:y0+L, (c_off+c)*32:(c_off+c+1)*32] = np.clip(np.round(cr[:L]), 0, 255).astype(np.uint8)

cv2.imwrite("page3.png", page3)
np.savez("photo_sol.npz", grid_ph_idx=grid_ph_idx, grid_ph_fl=grid_ph_fl)
print(f"[{time.time()-t0:.2f}s] Saved page3.png!")
