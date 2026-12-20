import numpy as np
import cv2
from scipy.ndimage import gaussian_filter1d

data = np.load("pieces_extracted.npz")
clean = data["clean"].astype(np.float32)
raw = data["raw"].astype(np.float32)
is_bot = data["is_bottom"]

letter_idx = []
for i in range(len(raw)):
    L = 312 if is_bot[i] else 320
    sub = raw[i, 2:L-2, 2:30, :]
    if (np.max(np.abs(sub - np.array([238.0, 248.0, 255.0])), axis=2) <= 3.5).mean() > 0.15:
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
rows_pieces = {r: [] for r in range(7)}

for idx in letter_idx:
    L = 312 if is_bot[idx] else 320
    sub = raw[idx, 1:L-1, 1:31, :]
    if (np.max(np.abs(sub - np.array([238.0, 248.0, 255.0])), axis=2) <= 3.5).all():
        (blank_bot if L == 312 else blank_reg).append(idx)
        continue
    if L == 312:
        s_up = score_ruled_lines(raw[idx], L, row_lines_up[6])
        s_fl = score_ruled_lines(raw[idx, :L][::-1, ::-1], L, row_lines_up[6])
        rows_pieces[6].append((idx, s_fl > s_up))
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

# Build oriented clean crops for rows 1..6 and compute left-right edge cost matrix!
def compute_lr_cost_matrix(crops, L):
    # crops: (M, 320, 32, 3) clean BGR
    M = len(crops)
    # Extrapolate half-pixel to the cut seam:
    # Right edge of A: 1.35 * col[31] - 0.35 * col[30] (clamped), PLUS col[31] itself
    # Also use blurred along y (sigma=1.1 and sigma=2.2) so diagonal handwriting strokes match strongly!
    R0 = crops[:, :L, 31, :]
    R_ext = np.clip(1.35 * crops[:, :L, 31, :] - 0.35 * crops[:, :L, 30, :], 0, 255)
    L0 = crops[:, :L, 0, :]
    L_ext = np.clip(1.35 * crops[:, :L, 0, :] - 0.35 * crops[:, :L, 1, :], 0, 255)
    
    R_b1 = gaussian_filter1d(0.5*(R0 + R_ext), sigma=1.1, axis=1)
    L_b1 = gaussian_filter1d(0.5*(L0 + L_ext), sigma=1.1, axis=1)
    R_b2 = gaussian_filter1d(0.5*(R0 + R_ext), sigma=2.2, axis=1)
    L_b2 = gaussian_filter1d(0.5*(L0 + L_ext), sigma=2.2, axis=1)
    
    # Also ink signal (deviation from cream + ruled line median across M pieces!)
    med_R = np.median(R_b1, axis=0, keepdims=True)
    med_L = np.median(L_b1, axis=0, keepdims=True)
    ink_R = np.linalg.norm(R_b1 - med_R, axis=2) # (M, L)
    ink_L = np.linalg.norm(L_b1 - med_L, axis=2) # (M, L)
    ink_R2 = gaussian_filter1d(ink_R, sigma=1.5, axis=1)
    ink_L2 = gaussian_filter1d(ink_L, sigma=1.5, axis=1)

    C = np.zeros((M, M), dtype=np.float32)
    for i in range(M):
        # Vectorized over j:
        d_raw = np.abs(R0[i][None] - L0).mean(axis=(1, 2))
        d_b1 = np.abs(R_b1[i][None] - L_b1).mean(axis=(1, 2))
        d_b2 = np.abs(R_b2[i][None] - L_b2).mean(axis=(1, 2))
        # Shift-tolerant min over dy in {-1, 0, +1}:
        d_s0 = np.abs(R_b1[i, 1:-1][None] - L_b1[:, 1:-1]).sum(axis=2)
        d_sm = np.abs(R_b1[i, 1:-1][None] - L_b1[:, :-2]).sum(axis=2) + 4.0
        d_sp = np.abs(R_b1[i, 1:-1][None] - L_b1[:, 2:]).sum(axis=2) + 4.0
        d_shift = np.minimum(d_s0, np.minimum(d_sm, d_sp)).mean(axis=1) / 3.0
        
        # Cosine / dot-product bonus when BOTH have ink at the same y!
        overlap = np.sum(np.minimum(ink_R2[i][None], ink_L2), axis=1) / L
        C[i] = 0.25 * d_raw + 0.35 * d_b1 + 0.15 * d_b2 + 0.45 * d_shift - 0.35 * overlap
        C[i, i] = 1e9
    return C

def solve_path_tsp(C, start_idx, end_idx, n_restarts=40):
    # Fixed endpoints start_idx -> ... -> end_idx over M nodes
    M = C.shape[0]
    inner = [k for k in range(M) if k != start_idx and k != end_idx]
    
    # Greedy bidirectional / best-buddy fragment builder + multi-start 2-opt + Or-opt (relocate block of size 1, 2, 3, 4, 5)!
    best_path = None
    best_cost = 1e18
    rng = np.random.default_rng(42)

    for trial in range(n_restarts):
        if trial == 0:
            # Greedy nearest neighbor from start_idx
            rem = set(inner)
            cur = start_idx
            seq = [start_idx]
            while rem:
                nxt = min(rem, key=lambda x: C[cur, x])
                seq.append(nxt)
                rem.remove(nxt)
                cur = nxt
            seq.append(end_idx)
        elif trial == 1:
            # Greedy edge-merging (Kruskal-like path fragments!)
            # Very strong for jigsaw strips because word-internal pieces merge first before blank word-gaps!
            in_deg = {k: 0 for k in range(M)}
            out_deg = {k: 0 for k in range(M)}
            nxt_map = {}
            prv_map = {}
            # Disallow incoming to start_idx, outgoing from end_idx
            edges = []
            for u in range(M):
                if u == end_idx: continue
                for v in range(M):
                    if v == start_idx or u == v: continue
                    # Mutual best-buddy Subtract min row/col slightly for ranking!
                    rank_c = C[u, v] - 0.3 * (C[u].min() + C[:, v].min())
                    edges.append((rank_c, u, v))
            edges.sort()
            comp_head = {k: k for k in range(M)}
            comp_tail = {k: k for k in range(M)}
            n_edges = 0
            for _, u, v in edges:
                if out_deg[u] or in_deg[v]: continue
                hu = comp_head[u]
                tv = comp_tail[v]
                if hu == v: continue # cycle
                if hu == start_idx and tv == end_idx and n_edges < M - 2:
                    continue # premature start->end closure
                out_deg[u] = 1
                in_deg[v] = 1
                nxt_map[u] = v
                prv_map[v] = u
                # Update head/tail of merged chain hu..u + v..tv
                cur_x = v
                while cur_x in nxt_map:
                    comp_head[cur_x] = hu
                    cur_x = nxt_map[cur_x]
                comp_head[cur_x] = hu
                cur_x = u
                while cur_x in prv_map:
                    comp_tail[cur_x] = tv
                    cur_x = prv_map[cur_x]
                comp_tail[cur_x] = tv
                n_edges += 1
                if n_edges == M - 1:
                    break
            seq = [start_idx]
            while seq[-1] in nxt_map:
                seq.append(nxt_map[seq[-1]])
            if len(seq) != M:
                rem = [k for k in inner if k not in seq]
                seq = [start_idx] + [k for k in seq if k in inner] + rem + [end_idx]
        else:
            # Perturb best_path with random block shuffles!
            p_in = list(best_path[1:-1])
            for _ in range(rng.integers(2, 6)):
                a, b = sorted(rng.choice(len(p_in), 2, replace=False))
                if rng.random() < 0.5:
                    blk = p_in[a:b+1]
                    del p_in[a:b+1]
                    ins = rng.integers(0, len(p_in)+1)
                    p_in[ins:ins] = blk
                else:
                    p_in[a:b+1] = p_in[a:b+1][::-1]
            seq = [start_idx] + p_in + [end_idx]

        # Local search: Or-opt (move block of length L_blk in 1..12 to any position!) + 2-opt!
        # Notice for directed strip ordering, moving a block WITHOUT reversing (Or-opt) is the #1 move (moving a word or letter!), while 2-opt reverses!
        improved = True
        while improved:
            improved = False
            # Or-opt (block relocation of sizes 1..15)
            for bsize in [1, 2, 3, 4, 5, 7, 10, 14]:
                i = 1
                while i + bsize <= M - 1:
                    u_prev = seq[i - 1]
                    b_first = seq[i]
                    b_last = seq[i + bsize - 1]
                    u_next = seq[i + bsize]
                    rem_gain = C[u_prev, b_first] + C[b_last, u_next] - C[u_prev, u_next]
                    best_delta = 1e-6
                    best_j = -1
                    for j in range(1, M):
                        if i <= j <= i + bsize:
                            continue
                        v_prev = seq[j - 1]
                        v_curr = seq[j]
                        ins_cost = C[v_prev, b_first] + C[b_last, v_curr] - C[v_prev, v_curr]
                        delta = rem_gain - ins_cost
                        if delta > best_delta:
                            best_delta = delta
                            best_j = j
                    if best_j != -1:
                        blk = seq[i:i+bsize]
                        if best_j < i:
                            seq = seq[:best_j] + blk + seq[best_j:i] + seq[i+bsize:]
                        else:
                            seq = seq[:i] + seq[i+bsize:best_j] + blk + seq[best_j:]
                        improved = True
                    else:
                        i += 1
        cost = sum(C[seq[k], seq[k+1]] for k in range(M - 1))
        if cost < best_cost:
            best_cost = cost
            best_path = list(seq)
    return best_path, best_cost

# Solve Rows 1..6 independently first!
grid_idx = np.full((7, 54), -1, dtype=int)
grid_flip = np.zeros((7, 54), dtype=bool)

# Place blank margins first (cols 0..3 and 50..53)
b_reg_ptr = 0
b_bot_ptr = 0
for r in range(1, 7):
    L = 312 if r == 6 else 320
    ys = row_lines_up[r]
    M = len(rows_pieces[r]) # 46
    crops_r = np.zeros((M, 320, 32, 3), dtype=np.float32)
    raws_r = np.zeros((M, 320, 32, 3), dtype=np.float32)
    for k, (idx, fl) in enumerate(rows_pieces[r]):
        crops_r[k] = flip_piece(clean[idx], L) if fl else clean[idx]
        raws_r[k] = flip_piece(raw[idx], L) if fl else raw[idx]
    
    # Find start_idx (lowest left ruled line cov) and end_idx (lowest right ruled line cov)
    l_covs, r_covs = [], []
    for k in range(M):
        d_l = np.array([238.0, 248.0, 255.0]) - raws_r[k, :L, 1:9, :]
        d_r = np.array([238.0, 248.0, 255.0]) - raws_r[k, :L, 23:31, :]
        p_l = (d_l[:,:,2] > 6.0) & (d_l[:,:,1] > 3.0)
        p_r = (d_r[:,:,2] > 6.0) & (d_r[:,:,1] > 3.0)
        l_covs.append(np.mean([p_l[max(0,int(y-1)):min(L,int(y+2))].mean() for y in ys]))
        r_covs.append(np.mean([p_r[max(0,int(y-1)):min(L,int(y+2))].mean() for y in ys]))
    start_k = int(np.argmin(l_covs))
    end_k = int(np.argmin(r_covs))
    
    C_lr = compute_lr_cost_matrix(crops_r, L)
    path, cost = solve_path_tsp(C_lr, start_k, end_k, n_restarts=50)
    print(f"Row {r}: solved 46-strip path, cost={cost:.3f}, start={start_k}, end={end_k}")
    
    for c_off, k in enumerate(path):
        idx, fl = rows_pieces[r][k]
        grid_idx[r, 4 + c_off] = idx
        grid_flip[r, 4 + c_off] = fl
    for c in [0, 1, 2, 3, 50, 51, 52, 53]:
        if r == 6:
            grid_idx[r, c] = blank_bot[b_bot_ptr]; b_bot_ptr += 1
        else:
            grid_idx[r, c] = blank_reg[b_reg_ptr]; b_reg_ptr += 1

# Now refine Rows 1..6 JOINTLY using cross-row top/bottom boundary cost!
# Let's check top-bottom cost between row r bottom (y=319) and row r+1 top (y=0), and swap/relocate blocks within each row r!
def get_crop(r, c):
    idx = grid_idx[r, c]
    fl = grid_flip[r, c]
    L = 312 if r == 6 else 320
    return flip_piece(clean[idx], L) if fl else clean[idx]

# Precompute crops for fast joint refinement & Row 0 solving
# Wait: first let's solve Row 0!
# Row 0 has 22 non-blank pieces (each can be flip=False or flip=True!) + 32 remaining blank_reg pieces = 54 pieces!
# Notice Row 1 top edge (y=0..2 of Row 1) has the first ruled line at y=0.5 AND handwriting crossing from Row 0 bottom (y=319)!
rem_blanks = blank_reg[b_reg_ptr:]
print("Remaining blanks for Row 0:", len(rem_blanks), "Non-blank Row 0:", len(rows_pieces[0]))

# For Row 0, create candidate pool: 22 non-blank pieces in BOTH orientations (44 states) + 1 canonical blank state!
# Even better: solve Row 0 by matching against Row 1's top edge + left-right continuity!
M0 = len(rows_pieces[0]) # 22
# Build 44 oriented non-blank crops + 32 blank crops -> or check how many of the 22 non-blank pieces touch Row 1's top edge!
r1_top = np.array([get_crop(1, c)[0, :, :] for c in range(54)]) # (54, 32, 3)
r1_top_ink = np.linalg.norm(np.array([238.0, 248.0, 255.0]) - r1_top, axis=2) # (54, 32)
print("Row 1 cols with ink at y=0 (max > 35):", np.where(r1_top_ink.max(axis=1) > 35)[0].tolist())

# Save current Rows 1..6 + preliminary Row 0 visualization right now to inspect!
# Quick DP / SA for Row 0 (54 slots, placing the 22 non-blank pieces with flip in {0,1} and 32 blank pieces):
r0_pool = [idx for (idx, _) in rows_pieces[0]] + list(rem_blanks) # 54 pieces!
# Precompute crops for r0_pool in flip=0 and flip=1:
r0_crops = np.zeros((54, 2, 320, 32, 3), dtype=np.float32)
for p_i, idx in enumerate(r0_pool):
    r0_crops[p_i, 0] = clean[idx]
    r0_crops[p_i, 1] = flip_piece(clean[idx], 320)

# Precompute LR cost (54, 2, 54, 2) and TB cost against Row 1 col c (54, 2, 54)
R_e = gaussian_filter1d(0.5*(r0_crops[:,:,:,31,:] + np.clip(1.35*r0_crops[:,:,:,31,:]-0.35*r0_crops[:,:,:,30,:],0,255)), 1.1, axis=2)
L_e = gaussian_filter1d(0.5*(r0_crops[:,:,:,0,:] + np.clip(1.35*r0_crops[:,:,:,0,:]-0.35*r0_crops[:,:,:,1,:],0,255)), 1.1, axis=2)
B_e = gaussian_filter1d(0.5*(r0_crops[:,:,319,:,:] + np.clip(1.35*r0_crops[:,:,319,:,:]-0.35*r0_crops[:,:,318,:,:],0,255)), 1.0, axis=2)

# Row 1 top edge (subtract average ruled line at y=0 of Row 1 so cream matches Row 0's un-ruled bottom!)
r1_top_ext = np.array([0.5*(get_crop(1,c)[0] + np.clip(1.35*get_crop(1,c)[0]-0.35*get_crop(1,c)[1],0,255)) for c in range(54)])
# Notice Row 1 y=0 has the blue ruled line (d_cream ~ [6, 25, 40]) across cols 4..49! Add that average ruled-line offset back on non-ink pixels so blank Row 0 bottom matches non-ink Row 1 top!
r1_rule_med = np.median(r1_top_ext[4:50], axis=(0, 1)) # BGR of ruled line at y=0
rule_offset = np.array([238.0, 248.0, 255.0]) - r1_rule_med
r1_top_adj = r1_top_ext.copy()
r1_top_adj[4:50] = np.clip(r1_top_adj[4:50] + rule_offset[None, None, :], 0, 255)
T1_e = gaussian_filter1d(r1_top_adj, 1.0, axis=1) # (54, 32, 3)

C0_tb = np.zeros((54, 2, 54), dtype=np.float32)
for p_i in range(54):
    for fl in range(2):
        C0_tb[p_i, fl] = np.abs(B_e[p_i, fl][None] - T1_e).mean(axis=(1, 2))

C0_lr = np.zeros((54, 2, 54, 2), dtype=np.float32)
for p_i in range(54):
    for fl_i in range(2):
        C0_lr[p_i, fl_i] = np.abs(R_e[p_i, fl_i][None, None] - L_e).mean(axis=(2, 3))

# Simulated annealing / swap+flip+block-move on Row 0 (takes ~1.5s!)
rng = np.random.default_rng(123)
perm0 = np.arange(54)
flips0 = np.zeros(54, dtype=int)

def row0_cost(p, f):
    tb = sum(C0_tb[p[c], f[c], c] for c in range(54))
    lr = sum(C0_lr[p[c], f[c], p[c+1], f[c+1]] for c in range(53))
    return 1.2 * lr + 0.8 * tb

cur_c = row0_cost(perm0, flips0)
best_p0, best_f0, best_c0 = perm0.copy(), flips0.copy(), cur_c

for step in range(40000):
    T = 2.0 * (0.01 ** (step / 40000))
    r_type = rng.random()
    p_new, f_new = perm0.copy(), flips0.copy()
    if r_type < 0.35:
        i, j = rng.choice(54, 2, replace=False)
        p_new[i], p_new[j] = p_new[j], p_new[i]
        f_new[i], f_new[j] = f_new[j], f_new[i]
        if rng.random() < 0.5: f_new[i] ^= 1
        if rng.random() < 0.5: f_new[j] ^= 1
    elif r_type < 0.60:
        i = rng.integers(0, 54)
        if p_new[i] < 22: # only flip non-blank
            f_new[i] ^= 1
        else:
            continue
    else:
        # Block move
        bsize = int(rng.integers(1, 10))
        i = int(rng.integers(0, 54 - bsize + 1))
        j = int(rng.integers(0, 54 - bsize + 1))
        if i == j: continue
        blk_p = p_new[i:i+bsize].copy()
        blk_f = f_new[i:i+bsize].copy()
        rem_p = np.delete(p_new, slice(i, i+bsize))
        rem_f = np.delete(f_new, slice(i, i+bsize))
        p_new = np.insert(rem_p, j, blk_p)
        f_new = np.insert(rem_f, j, blk_f)
    nc = row0_cost(p_new, f_new)
    if nc < cur_c or rng.random() < np.exp((cur_c - nc) / T):
        perm0, flips0, cur_c = p_new, f_new, nc
        if nc < best_c0:
            best_p0, best_f0, best_c0 = p_new.copy(), f_new.copy(), nc

print("Row 0 solved cost:", best_c0)
for c in range(54):
    grid_idx[0, c] = r0_pool[best_p0[c]]
    grid_flip[0, c] = bool(best_f0[c])

# Render page_letter.png (1728 x 2232) and save as page2.png too!
canvas = np.zeros((2232, 1728, 3), dtype=np.uint8)
for r in range(7):
    y0 = r * 320
    L = 312 if r == 6 else 320
    for c in range(54):
        cr = get_crop(r, c)
        canvas[y0:y0+L, c*32:(c+1)*32] = np.clip(np.round(cr[:L]), 0, 255).astype(np.uint8)

cv2.imwrite("page2.png", canvas)
np.savez("letter_solution.npz", grid_idx=grid_idx, grid_flip=grid_flip)
print("Saved page2.png!")
