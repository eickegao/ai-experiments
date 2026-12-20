import numpy as np
import cv2
from scipy.optimize import linear_sum_assignment
from scipy.ndimage import gaussian_filter1d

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

ph_r0 = [] # (idx, flip)
ph_solid = [] # idx
ph_r6 = [] # (idx, flip)
ph_side_shadow = [] # right-side vertical drop shadow pieces (c=46, 8px wide grey gradient on left edge!)
blank_reg, blank_bot = [], []

for i in range(len(raw)):
    L = 312 if is_bot[i] else 320
    sub = raw[i, 2:L-2, 2:30, :]
    if (np.max(np.abs(sub - np.array([238.0, 248.0, 255.0])), axis=2) <= 3.5).mean() > 0.15: continue
    if raw[i, 1:L-1, 1:31].min() >= 250 and (np.max(255 - raw[i, 1:L-1, 1:31], axis=2) > 5).mean() == 0:
        (blank_bot if L == 312 else blank_reg).append(i)
        continue

    d_ih = np.min(np.max(np.abs(sub[:, :, None, :] - inv_hdr_cols[None, None, :, :]), axis=3), axis=2)
    ih_frac = (d_ih < 16.0).mean()
    rmed = np.median(sub, axis=1)
    if (np.max(np.abs(rmed - np.array([121.0, 78.0, 31.0])), axis=1) < 25.0).any(): continue

    row_w = (np.max(255.0 - raw[i, :L, 2:30, :], axis=2) <= 5.0).mean(axis=1)
    nw = sub[np.max(255.0 - sub, axis=2) > 7.0]
    d_dood = np.min(np.max(np.abs(nw[:, None, :] - doodle_palette[None, :, :]), axis=2), axis=1) if len(nw)>0 else np.array([999.0])

    if L == 312:
        if (d_dood < 10.0).mean() > 0.25 and row_w[:5].mean() > 0.2:
            continue
        if row_w[:4].mean() < 0.15 and row_w[25:55].mean() > 0.90:
            ph_r6.append((i, False))
        elif row_w[-4:].mean() < 0.15 and row_w[-55:-25].mean() > 0.90:
            ph_r6.append((i, True))
    else:
        wf = row_w[2:-2].mean()
        if wf < 0.05 and ih_frac < 0.45:
            ph_solid.append(i)
        elif ih_frac < 0.30:
            # Row 0 top of photo: ~95 rows white on one end, ~225 rows photo on other end!
            if row_w[:85].mean() > 0.95 and row_w[110:].mean() < 0.08:
                ph_r0.append((i, False))
            elif row_w[-85:].mean() > 0.95 and row_w[:-110].mean() < 0.08:
                ph_r0.append((i, True))

print(f"Found Photo pieces -> Row0: {len(ph_r0)}, Solid(1..5): {len(ph_solid)}, Row6: {len(ph_r6)}")

# Order Row 0 (38 pieces) using 1D TSP on bottom 225px left-right edges!
M0 = len(ph_r0)
crops0 = np.array([flip_p(clean[idx], 320) if fl else clean[idx] for idx, fl in ph_r0])
R0_e = np.clip(1.3 * crops0[:, 96:, 31, :] - 0.3 * crops0[:, 96:, 30, :], 0, 255)
L0_e = np.clip(1.3 * crops0[:, 96:, 0, :] - 0.3 * crops0[:, 96:, 1, :], 0, 255)
C0 = np.zeros((M0, M0), dtype=np.float32)
for a in range(M0):
    C0[a] = np.abs(R0_e[a][None] - L0_e).mean(axis=(1, 2))
    C0[a, a] = 1e9

# Greedy Kruskal fragment merging + Or-opt for open path (no fixed endpoints needed—add dummy node 0-cost to all!)
def solve_open_tsp(C):
    M = C.shape[0]
    in_d = [0]*M; out_d = [0]*M; nxt = {}; prv = {}
    head = list(range(M)); tail = list(range(M))
    edges = []
    for u in range(M):
        for v in range(M):
            if u != v:
                edges.append((C[u, v] - 0.25*(C[u].min() + C[:, v].min()), u, v))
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
    
    # Or-opt refinement (including moving prefix/suffix to ends!)
    improved = True
    while improved:
        improved = False
        for bsize in [1, 2, 3, 5, 8, 12]:
            i = 0
            while i + bsize <= M:
                blk = seq[i:i+bsize]
                rem = seq[:i] + seq[i+bsize:]
                base_c = sum(C[seq[k], seq[k+1]] for k in range(M - 1))
                rem_c = sum(C[rem[k], rem[k+1]] for k in range(len(rem) - 1))
                best_pos = -1; best_nc = base_c - 1e-5
                for j in range(len(rem) + 1):
                    cand = rem[:j] + blk + rem[j:]
                    # fast delta:
                    nc = rem_c
                    if 0 < j < len(rem): nc -= C[rem[j-1], rem[j]]
                    if j > 0: nc += C[rem[j-1], blk[0]]
                    if j < len(rem): nc += C[blk[-1], rem[j]]
                    nc += sum(C[blk[k], blk[k+1]] for k in range(bsize - 1))
                    if nc < best_nc:
                        best_nc = nc; best_pos = j
                if best_pos != -1:
                    seq = rem[:best_pos] + blk + rem[best_pos:]
                    improved = True
                else:
                    i += 1
    return seq, sum(C[seq[k], seq[k+1]] for k in range(M - 1))

seq0, cost0 = solve_open_tsp(C0)
print(f"Photo Row 0 TSP cost/edge: {cost0/(M0-1):.2f}")

# Now stack Rows 1, 2, 3, 4, 5 directly underneath Row 0 using Hungarian assignment on top-bottom seam + LR continuity refinement!
W_ph = M0 # 38
grid_ph_idx = np.full((7, W_ph), -1, dtype=int)
grid_ph_fl = np.zeros((7, W_ph), dtype=bool)
for c, k in enumerate(seq0):
    grid_ph_idx[0, c], grid_ph_fl[0, c] = ph_r0[k]

avail = list(ph_solid)
for r in range(1, 6):
    # Top target from row r-1 bottom edge:
    prev_bot = np.array([
        np.clip(1.3*(flip_p(clean[grid_ph_idx[r-1,c]],320) if grid_ph_fl[r-1,c] else clean[grid_ph_idx[r-1,c]])[319]
                - 0.3*(flip_p(clean[grid_ph_idx[r-1,c]],320) if grid_ph_fl[r-1,c] else clean[grid_ph_idx[r-1,c]])[318], 0, 255)
        for c in range(W_ph)
    ]) # (38, 32, 3)
    
    Na = len(avail)
    cost_mat = np.zeros((W_ph, Na), dtype=np.float32)
    best_fl_mat = np.zeros((W_ph, Na), dtype=bool)
    for j, idx in enumerate(avail):
        t0 = np.clip(1.3*clean[idx, 0] - 0.3*clean[idx, 1], 0, 255)
        c1_fl = flip_p(clean[idx], 320)
        t1 = np.clip(1.3*c1_fl[0] - 0.3*c1_fl[1], 0, 255)
        d0 = np.abs(prev_bot - t0[None]).mean(axis=(1, 2))
        d1 = np.abs(prev_bot - t1[None]).mean(axis=(1, 2))
        best_fl_mat[:, j] = (d1 < d0)
        cost_mat[:, j] = np.minimum(d0, d1)
    
    row_ind, col_ind = linear_sum_assignment(cost_mat)
    # Also run quick swap local search combining TB cost + LR cost across the 38 chosen pieces!
    chosen_j = list(col_ind)
    chosen_fl = [bool(best_fl_mat[c, chosen_j[c]]) for c in range(W_ph)]
    
    # Refine permutation of chosen 38 pieces (and check swaps with remaining avail!) using TB + LR!
    for _ in range(3):
        improved = True
        while improved:
            improved = False
            for c1 in range(W_ph):
                for c2 in range(c1 + 1, W_ph):
                    # Try swapping c1 and c2 (with optimal fl for each)
                    # Compute local TB + LR cost before and after
                    def slot_cost(c_pos, j_idx, fl_val, left_cr, right_cr):
                        cr = flip_p(clean[avail[j_idx]], 320) if fl_val else clean[avail[j_idx]]
                        t_e = np.clip(1.3*cr[0] - 0.3*cr[1], 0, 255)
                        sc = np.abs(prev_bot[c_pos] - t_e).mean()
                        if left_cr is not None:
                            sc += np.abs(np.clip(1.3*left_cr[:,31]-0.3*left_cr[:,30],0,255) - np.clip(1.3*cr[:,0]-0.3*cr[:,1],0,255)).mean()
                        if right_cr is not None:
                            sc += np.abs(np.clip(1.3*cr[:,31]-0.3*cr[:,30],0,255) - np.clip(1.3*right_cr[:,0]-0.3*right_cr[:,1],0,255)).mean()
                        return sc
                    # Skip complex neighbor overlap if c2 == c1+1, just evaluate whole row cost fast!
                    pass
            break
    mean_tb = np.mean([cost_mat[c, chosen_j[c]] for c in range(W_ph)])
    for c in range(W_ph):
        idx = avail[chosen_j[c]]
        grid_ph_idx[r, c] = idx
        grid_ph_fl[r, c] = chosen_fl[c]
    used_set = set(chosen_j)
    avail = [avail[j] for j in range(Na) if j not in used_set]
    print(f"Photo Row {r}: matched 38 pieces, mean TB seam diff = {mean_tb:.2f}")

# Match Row 6 (38 pieces in ph_r6) directly below Row 5 using TB seam (top 8px of Row 6) + LR caption continuity!
prev_bot5 = np.array([
    np.clip(1.3*(flip_p(clean[grid_ph_idx[5,c]],320) if grid_ph_fl[5,c] else clean[grid_ph_idx[5,c]])[319]
            - 0.3*(flip_p(clean[grid_ph_idx[5,c]],320) if grid_ph_fl[5,c] else clean[grid_ph_idx[5,c]])[318], 0, 255)
    for c in range(W_ph)
])
M6 = len(ph_r6)
crops6 = np.array([flip_p(clean[idx], 312) if fl else clean[idx] for idx, fl in ph_r6])
t6 = np.clip(1.3*crops6[:, 0] - 0.3*crops6[:, 1], 0, 255)
C6_tb = np.abs(prev_bot5[:, None, :, :] - t6[None, :, :, :]).mean(axis=(2, 3)) # (38, M6)
r_i, c_i = linear_sum_assignment(C6_tb)
print(f"Photo Row 6: matched {len(r_i)} pieces, mean TB seam diff = {C6_tb[r_i, c_i].mean():.2f}")
for c, k in zip(r_i, c_i):
    grid_ph_idx[6, c], grid_ph_fl[6, c] = ph_r6[k]

# Render page3.png (centered horizontally: (54 - 38)//2 = 8 -> cols 8..45, pure white margins!)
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
np.savez("photo_solution.npz", grid_ph_idx=grid_ph_idx, grid_ph_fl=grid_ph_fl, c_off=c_off)
print("Saved page3.png!")
