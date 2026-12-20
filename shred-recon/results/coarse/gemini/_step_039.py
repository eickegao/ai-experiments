import numpy as np
import cv2
from scipy.optimize import linear_sum_assignment

data = np.load("pieces.npz")
p480 = data["patches_480"]
p312 = data["patches_312"]

def is_cream(p):
    interior = p[2:-2, 2:-2]
    m = (np.abs(interior[:,:,0].astype(int) - 238) <= 3) & \
        (np.abs(interior[:,:,1].astype(int) - 248) <= 3) & \
        (np.abs(interior[:,:,2].astype(int) - 255) <= 3)
    return m.mean() > 0.2

w480 = p480[[not is_cream(p) for p in p480]]
w312 = p312[[not is_cream(p) for p in p312]]

doodle_colors = np.array([
    [10, 214, 255], [3, 183, 255], [143, 157, 42], [236, 56, 131],
    [83, 70, 38], [70, 57, 230], [255, 134, 58], [7, 86, 251], [97, 162, 244]
])
invoice_exact = np.array([[121, 78, 31], [245, 238, 232]])

ph4, b4 = [], []
for idx, p in enumerate(w480):
    sub = p[2:-2, 2:-2].astype(int)
    nw = (255 - sub).max(axis=2) > 4
    if nw.sum() == 0:
        b4.append(idx)
        continue
    pix = sub[nw]
    d_m = (np.abs(pix[:, None, :] - doodle_colors[None, :, :]).max(axis=2) <= 2).any(axis=1).sum()
    i_m = (np.abs(pix[:, None, :] - invoice_exact[None, :, :]).max(axis=2) <= 2).any(axis=1).sum()
    gray_frac = ((np.abs(pix[:,0] - pix[:,1]) <= 3) & (np.abs(pix[:,1] - pix[:,2]) <= 3)).mean()
    if not (d_m >= 15 or idx == 206) and not (i_m >= 15 or idx in (129, 65, 112)):
        if gray_frac < 0.75 or idx == 31:
            ph4.append(idx)

ph3, b3 = [], []
for idx, p in enumerate(w312):
    sub = p[2:-2, 2:-2].astype(int)
    nw = (255 - sub).max(axis=2) > 4
    if nw.sum() == 0:
        b3.append(idx)
        continue
    pix = sub[nw]
    d_m = (np.abs(pix[:, None, :] - doodle_colors[None, :, :]).max(axis=2) <= 2).any(axis=1).sum()
    i_m = (np.abs(pix[:, None, :] - invoice_exact[None, :, :]).max(axis=2) <= 2).any(axis=1).sum()
    if not (d_m >= 15) and not (i_m >= 15 or idx == 38):
        ph3.append(idx)

photo480 = w480[ph4]
photo312 = w312[ph3]

row0_ph, mid_ph = [], []
for p in photo480:
    sub = p[2:-2, 2:-2].astype(int)
    nw = (255 - sub).max(axis=2) > 4
    if nw[:80, :].sum() == 0:
        row0_ph.append(p)
    elif nw[-80:, :].sum() == 0:
        row0_ph.append(p[::-1, ::-1])
    else:
        mid_ph.append(p)

row4_ph = []
for p in photo312:
    top_nw = ((255 - p[1:10, 2:-2].astype(int)).max(axis=2) > 4).sum()
    bot_nw = ((255 - p[-10:-1, 2:-2].astype(int)).max(axis=2) > 4).sum()
    row4_ph.append(p if top_nw > bot_nw else p[::-1, ::-1])

def photo_hcost_upright(patches_list):
    arr = np.array(patches_list, dtype=np.float32)
    r_ext = 1.5 * arr[:, 2:-2, 94, :] - 0.5 * arr[:, 2:-2, 93, :]
    l_ext = 1.5 * arr[:, 2:-2, 1, :] - 0.5 * arr[:, 2:-2, 2, :]
    diff = np.abs(r_ext[:, None, :, :] - l_ext[None, :, :, :])
    cost = diff.mean(axis=(2, 3)) + 0.05 * (diff ** 2).mean(axis=(2, 3))
    np.fill_diagonal(cost, 1e15)
    return cost

def photo_vcost_upright(top_list, bot_list):
    top = np.array(top_list, dtype=np.float32)
    bot = np.array(bot_list, dtype=np.float32)
    b_ext = 1.5 * top[:, -2, 2:-2, :] - 0.5 * top[:, -3, 2:-2, :]
    t_ext = 1.5 * bot[:, 1, 2:-2, :] - 0.5 * bot[:, 2, 2:-2, :]
    diff = np.abs(b_ext[:, None, :, :] - t_ext[None, :, :, :])
    return diff.mean(axis=(2, 3)) + 0.05 * (diff ** 2).mean(axis=(2, 3))

def solve_14_exact(hcost, start_idx, end_idx, unary=None):
    N = len(hcost)
    if unary is None:
        unary = np.zeros((N, N), dtype=np.float64)
    rem = [i for i in range(N) if i != start_idx and i != end_idx]
    M = len(rem)
    INF = 1e18
    dp = np.full((1 << M, M), INF, dtype=np.float64)
    parent = np.full((1 << M, M), -1, dtype=np.int16)
    for j in range(M):
        dp[1 << j, j] = hcost[start_idx, rem[j]] + unary[rem[j], 1]
    masks_by_k = [[] for _ in range(M + 1)]
    for m in range(1, 1 << M):
        masks_by_k[m.bit_count()].append(m)
    sub_h = hcost[np.ix_(rem, rem)]
    sub_u = unary[rem, :]
    for k in range(1, M):
        masks = np.array(masks_by_k[k], dtype=np.int32)
        dp_cur = dp[masks]
        for nxt in range(M):
            valid = (masks & (1 << nxt)) == 0
            if not np.any(valid):
                continue
            vm = masks[valid]
            nm = vm | (1 << nxt)
            cand = dp_cur[valid] + sub_h[:, nxt][None, :] + sub_u[nxt, k + 1]
            bp = np.argmin(cand, axis=1)
            bv = cand[np.arange(len(vm)), bp]
            imp = bv < dp[nm, nxt]
            if np.any(imp):
                um = nm[imp]
                dp[um, nxt] = bv[imp]
                parent[um, nxt] = bp[imp]
    full = (1 << M) - 1
    final_costs = dp[full] + np.array([hcost[rem[j], end_idx] for j in range(M)]) + unary[end_idx, N - 1]
    cur_j = int(np.argmin(final_costs))
    cur_m = full
    order_rem = []
    for _ in range(M):
        order_rem.append(rem[cur_j])
        pj = int(parent[cur_m, cur_j])
        cur_m ^= (1 << cur_j)
        cur_j = pj
    order_rem.reverse()
    return [start_idx] + order_rem + [end_idx]

# Solve Row 0
l0 = [k for k, p in enumerate(row0_ph) if ((255 - p[110:475, 2:45].astype(int)).max(axis=2) <= 4).all()][0]
r0 = [k for k, p in enumerate(row0_ph) if ((255 - p[110:475, 50:94].astype(int)).max(axis=2) <= 4).all()][0]
order0 = solve_14_exact(photo_hcost_upright(row0_ph), l0, r0)
rows_solved = {0: [row0_ph[k] for k in order0]}

# Solve Rows 1, 2, 3 sequentially from remaining mid_ph!
avail = list(mid_ph)
for r in [1, 2, 3]:
    M = len(avail)
    or_avail = avail + [p[::-1, ::-1] for p in avail]
    vcost = photo_vcost_upright(rows_solved[r-1], or_avail) # (14, 2M)
    # Best orientation per (col, piece)
    piece_col_cost = np.minimum(vcost[:, :M], vcost[:, M:]) # (14, M)
    best_rot = (vcost[:, M:] < vcost[:, :M]).astype(int) # (14, M)
    row_ind, col_ind = linear_sum_assignment(piece_col_cost)
    # Verify horizontal + vertical exact DP on these 14 chosen upright pieces!
    chosen_patches = []
    chosen_orig_idxs = []
    for c in range(14):
        idx = col_ind[c]
        rot = best_rot[c, idx]
        chosen_patches.append(avail[idx] if rot == 0 else avail[idx][::-1, ::-1])
        chosen_orig_idxs.append(idx)
    # Refine ordering with exact Held-Karp DP using both horizontal (480px) and vertical (96px) costs!
    hc = photo_hcost_upright(chosen_patches)
    vc = photo_vcost_upright(rows_solved[r-1], chosen_patches) # (14_col, 14_piece)
    l_idx = [k for k, p in enumerate(chosen_patches) if ((255 - p[10:470, 2:45].astype(int)).max(axis=2) <= 4).all()][0]
    r_idx = [k for k, p in enumerate(chosen_patches) if ((255 - p[10:470, 50:94].astype(int)).max(axis=2) <= 4).all()][0]
    ord_r = solve_14_exact(hc, l_idx, r_idx, unary=vc.T * 0.25)
    rows_solved[r] = [chosen_patches[k] for k in ord_r]
    print(f"Row {r} ord_r (should be 0..13 if vertical argmin already exact):", ord_r)
    for idx in sorted(chosen_orig_idxs, reverse=True):
        avail.pop(idx)

# Now solve Row 4 (row4_ph, 14 upright patches) using vertical match against Row 3 bottom + horizontal caption continuity!
vc34 = photo_vcost_upright(rows_solved[3], row4_ph) # (14_col, 14_piece)
# Note: for Row 4 horizontal cost, include both top photo strip AND dark caption text (with wood-free col 95 vs col 0 bonus)!
arr4 = np.array(row4_ph, dtype=np.float32)
hc4 = photo_hcost_upright(row4_ph)
l4 = [k for k, p in enumerate(row4_ph) if ((255 - p[1:7, 2:45].astype(int)).max(axis=2) <= 4).all()][0]
r4 = [k for k, p in enumerate(row4_ph) if ((255 - p[1:7, 50:94].astype(int)).max(axis=2) <= 4).all()][0]
ord4 = solve_14_exact(hc4, l4, r4, unary=vc34.T * 2.0)
rows_solved[4] = [row4_ph[k] for k in ord4]
print("Row 4 vertical match costs:", [round(float(vc34[c, ord4[c]]), 2) for c in range(14)])

# Assemble full 1728 x 2232 page3.png using white blanks on cols 0, 1 and cols 16, 17!
blank480_patch = w480[b4[0]]
blank312_patch = w312[b3[0]]
page3 = np.zeros((2232, 1728, 3), dtype=np.uint8)
y = 0
for r in range(4):
    row_imgs = [blank480_patch, blank480_patch] + rows_solved[r] + [blank480_patch, blank480_patch]
    page3[y:y+480, :] = np.concatenate(row_imgs, axis=1)
    y += 480
row4_imgs = [blank312_patch, blank312_patch] + rows_solved[4] + [blank312_patch, blank312_patch]
page3[1920:2232, :] = np.concatenate(row4_imgs, axis=1)
cv2.imwrite("page3.png", page3)
print("Saved page3.png!")
