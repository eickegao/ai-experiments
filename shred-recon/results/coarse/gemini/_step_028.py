import numpy as np
import cv2
from scipy.ndimage import gaussian_filter1d

data = np.load("pieces.npz")
p480 = data["patches_480"]
p312 = data["patches_312"]

def is_cream(p):
    interior = p[2:-2, 2:-2]
    m = (np.abs(interior[:,:,0].astype(int) - 238) <= 3) & \
        (np.abs(interior[:,:,1].astype(int) - 248) <= 3) & \
        (np.abs(interior[:,:,2].astype(int) - 255) <= 3)
    return m.mean() > 0.2

c480 = p480[[is_cream(p) for p in p480]]
c312 = p312[[is_cream(p) for p in p312]]
bg = np.array([238.0, 248.0, 255.0], dtype=np.float32)

# Verify wood-free projection on blank cream pieces col 0 and col 95!
blank_c = np.array([p for p in c480 if (np.abs(p[2:-2, 2:-2].astype(float) - bg).max(axis=-1) > 8).sum() == 0], dtype=np.float32)
d0 = blank_c[:, 2:-2, 0, :] - bg
wf1 = d0[:, :, 2] - 0.45 * d0[:, :, 0]
wf2 = d0[:, :, 1] - 0.74 * d0[:, :, 0]
print("Wood-free col 0 max abs on 8 blank pieces:", np.abs(wf1).max(), np.abs(wf2).max(), "std:", wf1.std(), wf2.std())

def detect_ruled_ys(p):
    m = (np.abs(p[:, 2:-2, 0].astype(int) - 232) <= 4) & \
        (np.abs(p[:, 2:-2, 1].astype(int) - 216) <= 4) & \
        (np.abs(p[:, 2:-2, 2].astype(int) - 205) <= 4)
    counts = m.sum(axis=1)
    pair_counts = counts[:-1] + counts[1:]
    ys = []
    y = 1
    while y < len(pair_counts) - 1:
        if pair_counts[y] >= 12 and pair_counts[y] >= pair_counts[y-1] and pair_counts[y] >= pair_counts[y+1]:
            ys.append(y + 0.5)
            y += 10
        else:
            y += 1
    return ys

targets_480 = {
    (0, 0): 56.5, (0, 1): 70.5,
    (1, 0): 16.5, (1, 1): 22.5,
    (2, 0): 64.5, (2, 1): 62.5,
    (3, 0): 24.5, (3, 1): 14.5,
}

rows_patches = {0: [], 1: [], 2: [], 3: [], 4: []}
blanks_480, blanks_312 = [], []
for p in c480:
    if (np.abs(p[2:-2, 2:-2].astype(float) - bg).max(axis=-1) > 8).sum() == 0:
        blanks_480.append(p)
    else:
        ys = detect_ruled_ys(p)
        med_mod = np.median([y % 88 for y in ys])
        r, rot = min(targets_480.keys(), key=lambda k: abs(med_mod - targets_480[k]))
        rows_patches[r].append(p if rot == 0 else p[::-1, ::-1])

for p in c312:
    if (np.abs(p[2:-2, 2:-2].astype(float) - bg).max(axis=-1) > 8).sum() == 0:
        blanks_312.append(p)
    else:
        ys = detect_ruled_ys(p)
        rows_patches[4].append(p if abs(ys[0] - 72.5) < 2.0 else p[::-1, ::-1])

def wood_free_feat(rgb_diff):
    # rgb_diff shape (..., 3) in BGR
    c1 = rgb_diff[..., 2] - 0.45 * rgb_diff[..., 0]
    c2 = rgb_diff[..., 1] - 0.74 * rgb_diff[..., 0]
    return np.stack([c1, c2], axis=-1)

def row_horiz_cost(patches_list):
    arr = np.array(patches_list, dtype=np.float32) # (16, H, 96, 3)
    bg_prof = np.median(arr[:, :, 10:-10, :], axis=(0, 2))[:, None, :] # (H, 1, 3)

    # Outermost col 95 and col 0 using wood-free projection (1 px apart!)
    r0_wf = wood_free_feat(arr[:, 1:-1, 95, :] - bg_prof[1:-1, 0, :])
    l0_wf = wood_free_feat(arr[:, 1:-1, 0, :] - bg_prof[1:-1, 0, :])
    # Zero out tiny <3 wood-free noise so blank stays exact 0
    r0_wf[np.abs(r0_wf) < 3.5] = 0.0
    l0_wf[np.abs(l0_wf) < 3.5] = 0.0

    # Col 94 and col 1 (full BGR, zero wood bleed!)
    r1 = arr[:, 1:-1, 94, :] - bg_prof[1:-1, 0, :]
    l1 = arr[:, 1:-1, 1, :] - bg_prof[1:-1, 0, :]
    r1[np.abs(r1) < 3.0] = 0.0
    l1[np.abs(l1) < 3.0] = 0.0

    N = len(arr)
    # Multi-scale vertical smoothing + binary ink presence indicator!
    r0_s1 = gaussian_filter1d(r0_wf, sigma=0.9, axis=1).reshape(N, -1)
    l0_s1 = gaussian_filter1d(l0_wf, sigma=0.9, axis=1).reshape(N, -1)
    r0_s2 = gaussian_filter1d(r0_wf, sigma=2.0, axis=1).reshape(N, -1)
    l0_s2 = gaussian_filter1d(l0_wf, sigma=2.0, axis=1).reshape(N, -1)

    r1_s = gaussian_filter1d(r1, sigma=1.8, axis=1).reshape(N, -1)
    l1_s = gaussian_filter1d(l1, sigma=1.8, axis=1).reshape(N, -1)

    # Also binary ink mask at col 95 / col 94 vs col 0 / col 1!
    # Every real pen stroke crossing has amplitude ~40-90; binary indicator weights ALL strokes equally (not dominated by 1 thick stroke)!
    r_bin = ((np.abs(r0_wf).max(axis=-1) > 8) | (np.abs(r1).max(axis=-1) > 12)).astype(np.float32)
    l_bin = ((np.abs(l0_wf).max(axis=-1) > 8) | (np.abs(l1).max(axis=-1) > 12)).astype(np.float32)
    r_bin_s = gaussian_filter1d(r_bin, sigma=1.5, axis=1)
    l_bin_s = gaussian_filter1d(l_bin, sigma=1.5, axis=1)

    def pair_cost(A, B, reward=4.2):
        nA = (A**2).sum(axis=1)[:, None]
        nB = (B**2).sum(axis=1)[None, :]
        dot = A @ B.T
        return nA + nB - reward * np.maximum(0, dot) + 1.5 * np.minimum(0, -dot)

    cost = (2.5 * pair_cost(r0_s1, l0_s1, 4.2) +
            1.5 * pair_cost(r0_s2, l0_s2, 4.2) +
            0.8 * pair_cost(r1_s, l1_s, 4.0) +
            2500.0 * pair_cost(r_bin_s, l_bin_s, 4.2))
    np.fill_diagonal(cost, 1e15)
    return cost

def vert_pair_cost(top_list, bot_list):
    top = np.array(top_list, dtype=np.float32)
    bot = np.array(bot_list, dtype=np.float32)
    b0_wf = wood_free_feat(top[:, -1, 1:-1, :] - bg)
    t0_wf = wood_free_feat(bot[:, 0, 1:-1, :] - bg)
    b0_wf[np.abs(b0_wf) < 3.5] = 0.0
    t0_wf[np.abs(t0_wf) < 3.5] = 0.0

    b1 = top[:, -2, 1:-1, :] - bg
    t1 = bot[:, 1, 1:-1, :] - bg
    N, M = len(top), len(bot)
    b0_s = gaussian_filter1d(b0_wf, sigma=1.2, axis=1).reshape(N, -1)
    t0_s = gaussian_filter1d(t0_wf, sigma=1.2, axis=1).reshape(M, -1)
    b1_s = gaussian_filter1d(b1, sigma=1.8, axis=1).reshape(N, -1)
    t1_s = gaussian_filter1d(t1, sigma=1.8, axis=1).reshape(M, -1)

    def pair_cost(A, B, reward=4.2):
        nA = (A**2).sum(axis=1)[:, None]
        nB = (B**2).sum(axis=1)[None, :]
        dot = A @ B.T
        return nA + nB - reward * np.maximum(0, dot) + 1.5 * np.minimum(0, -dot)

    return 2.5 * pair_cost(b0_s, t0_s, 4.2) + 0.8 * pair_cost(b1_s, t1_s, 4.0)

def solve_row_exact(hcost, start_idx, unary_cost=None, end_idx=None):
    N = 16
    if unary_cost is None:
        unary_cost = np.zeros((N, N), dtype=np.float64)
    rem = [i for i in range(N) if i != start_idx]
    M = 15
    INF = 1e18
    dp = np.full((1 << M, M), INF, dtype=np.float64)
    parent = np.full((1 << M, M), -1, dtype=np.int16)

    for j in range(M):
        dp[1 << j, j] = hcost[start_idx, rem[j]] + unary_cost[rem[j], 1]

    masks_by_k = [[] for _ in range(M + 1)]
    for mask in range(1, 1 << M):
        masks_by_k[mask.bit_count()].append(mask)

    sub_h = hcost[np.ix_(rem, rem)]
    sub_u = unary_cost[rem, :]

    for k in range(1, M):
        masks = np.array(masks_by_k[k], dtype=np.int32)
        dp_cur = dp[masks]
        for nxt in range(M):
            valid = (masks & (1 << nxt)) == 0
            if not np.any(valid):
                continue
            v_masks = masks[valid]
            nxt_masks = v_masks | (1 << nxt)
            cand = dp_cur[valid] + sub_h[:, nxt][None, :] + sub_u[nxt, k + 1]
            best_prev = np.argmin(cand, axis=1)
            best_val = cand[np.arange(len(v_masks)), best_prev]
            improve = best_val < dp[nxt_masks, nxt]
            if np.any(improve):
                upd_m = nxt_masks[improve]
                dp[upd_m, nxt] = best_val[improve]
                parent[upd_m, nxt] = best_prev[improve]

    full_mask = (1 << M) - 1
    last_j = rem.index(end_idx) if end_idx is not None else int(np.argmin(dp[full_mask]))
    order_rem = []
    cur_m, cur_j = full_mask, last_j
    for _ in range(M):
        order_rem.append(rem[cur_j])
        prev_j = int(parent[cur_m, cur_j])
        cur_m ^= (1 << cur_j)
        cur_j = prev_j
    order_rem.reverse()
    return [start_idx] + order_rem

start_idxs, end_idxs = {}, {}
for r in range(5):
    ps = rows_patches[r]
    red_scores = [((p[2:-2, 44:51, 2].astype(int) - p[2:-2, 44:51, 1].astype(int)) > 30).sum() for p in ps]
    start_idxs[r] = int(np.argmax(red_scores))
    right_nonbg = [(np.abs(p[2:-2, 92:95].astype(float) - bg).max(axis=-1) > 6).sum() for p in ps]
    zero_r = [k for k, v in enumerate(right_nonbg) if v == 0 and k != start_idxs[r]]
    end_idxs[r] = zero_r[0] if len(zero_r) == 1 else None

hcosts = {r: row_horiz_cost(rows_patches[r]) for r in range(5)}
vcosts = {r: vert_pair_cost(rows_patches[r], rows_patches[r+1]) for r in range(4)}

orders = {r: solve_row_exact(hcosts[r], start_idxs[r], None, end_idxs[r]) for r in range(5)}
for sweep in range(4):
    for r in range(5):
        unary = np.zeros((16, 16), dtype=np.float64)
        if r > 0:
            for pos in range(16):
                unary[:, pos] += 2.5 * vcosts[r-1][orders[r-1][pos], :]
        if r < 4:
            for pos in range(16):
                unary[:, pos] += 2.5 * vcosts[r][:, orders[r+1][pos]]
        orders[r] = solve_row_exact(hcosts[r], start_idxs[r], unary, end_idxs[r])

page_letter = np.zeros((2232, 1728, 3), dtype=np.uint8)
y = 0
for r in range(4):
    row_list = [blanks_480[2*r]] + [rows_patches[r][k] for k in orders[r]] + [blanks_480[2*r + 1]]
    page_letter[y:y+480, :] = np.concatenate(row_list, axis=1)
    y += 480
row4_list = [blanks_312[0]] + [rows_patches[4][k] for k in orders[4]] + [blanks_312[1]]
page_letter[1920:2232, :] = np.concatenate(row4_list, axis=1)
cv2.imwrite("page1.png", page_letter)
print("Updated page1.png!")
