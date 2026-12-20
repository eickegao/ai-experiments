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
blanks_480 = []
blanks_312 = []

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

# Compute horizontal cost within each row (16 upright patches) subtracting median ruled-paper y-profile!
def row_horiz_cost(patches_list):
    arr = np.array(patches_list, dtype=np.float32) # (16, H, 96, 3)
    # Median across pieces and interior cols gives exact ruled paper background profile (H, 1, 3)!
    bg_prof = np.median(arr[:, :, 10:-10, :], axis=(0, 2), keepdims=False)[:, None, :] # (H, 1, 3)
    
    # Wait: ALSO keep raw deviation from cream bg for blue-ruled-line continuity at col 1 and col 16!
    # Because col 16 has NO ruled line on its right edge, so ruled-line mismatch prevents putting col 16 in the middle!
    r_raw = arr[:, 1:-1, 94, :] - bg
    l_raw = arr[:, 1:-1, 1, :] - bg
    
    r1 = arr[:, 1:-1, 94, :] - bg_prof[1:-1, 0, :]
    r2 = arr[:, 1:-1, 93, :] - bg_prof[1:-1, 0, :]
    l1 = arr[:, 1:-1, 1, :] - bg_prof[1:-1, 0, :]
    l2 = arr[:, 1:-1, 2, :] - bg_prof[1:-1, 0, :]

    N = len(arr)
    r_s1 = gaussian_filter1d(r1, sigma=1.2, axis=1).reshape(N, -1)
    l_s1 = gaussian_filter1d(l1, sigma=1.2, axis=1).reshape(N, -1)
    r_s2 = gaussian_filter1d(0.7*r1 + 0.3*r2, sigma=2.5, axis=1).reshape(N, -1)
    l_s2 = gaussian_filter1d(0.7*l1 + 0.3*l2, sigma=2.5, axis=1).reshape(N, -1)
    
    rr_s = gaussian_filter1d(r_raw, sigma=1.0, axis=1).reshape(N, -1)
    lr_s = gaussian_filter1d(l_raw, sigma=1.0, axis=1).reshape(N, -1)

    def pair_cost(A, B, reward=3.4):
        nA = (A**2).sum(axis=1)[:, None]
        nB = (B**2).sum(axis=1)[None, :]
        dot = A @ B.T
        return nA + nB - reward * np.maximum(0, dot) + 1.0 * np.minimum(0, -dot)

    cost = pair_cost(r_s1, l_s1, 3.4) + 0.8 * pair_cost(r_s2, l_s2, 3.4) + 0.4 * pair_cost(rr_s, lr_s, 2.5)
    np.fill_diagonal(cost, 1e15)
    return cost

def vert_pair_cost(top_list, bot_list):
    top = np.array(top_list, dtype=np.float32)
    bot = np.array(bot_list, dtype=np.float32)
    b1 = top[:, -2, 1:-1, :] - bg
    b2 = top[:, -3, 1:-1, :] - bg
    t1 = bot[:, 1, 1:-1, :] - bg
    t2 = bot[:, 2, 1:-1, :] - bg

    N, M = len(top), len(bot)
    b_s1 = gaussian_filter1d(b1, sigma=1.2, axis=1).reshape(N, -1)
    t_s1 = gaussian_filter1d(t1, sigma=1.2, axis=1).reshape(M, -1)
    b_s2 = gaussian_filter1d(0.7*b1 + 0.3*b2, sigma=2.5, axis=1).reshape(N, -1)
    t_s2 = gaussian_filter1d(0.7*t1 + 0.3*t2, sigma=2.5, axis=1).reshape(M, -1)

    def pair_cost(A, B, reward=3.4):
        nA = (A**2).sum(axis=1)[:, None]
        nB = (B**2).sum(axis=1)[None, :]
        dot = A @ B.T
        return nA + nB - reward * np.maximum(0, dot) + 1.0 * np.minimum(0, -dot)

    return pair_cost(b_s1, t_s1, 3.4) + 0.8 * pair_cost(b_s2, t_s2, 3.4)

# Vectorized Held-Karp exact DP for 16 items with fixed start item `start_idx` (the red vertical line piece!)
# unary_cost: shape (16, 16) -> cost of placing piece i at position pos in 0..15!
def solve_row_exact(hcost, start_idx, unary_cost=None, end_idx=None):
    N = 16
    if unary_cost is None:
        unary_cost = np.zeros((N, N), dtype=np.float64)
    # Map remaining 15 items to 0..14!
    rem = [i for i in range(N) if i != start_idx]
    M = 15
    INF = 1e18
    dp = np.full((1 << M, M), INF, dtype=np.float64)
    parent = np.full((1 << M, M), -1, dtype=np.int16)

    # Position 1 (second item in chain, after start_idx at position 0)
    for j in range(M):
        dp[1 << j, j] = hcost[start_idx, rem[j]] + unary_cost[rem[j], 1]

    # Group masks by popcount k = 1..14
    masks_by_k = [[] for _ in range(M + 1)]
    for mask in range(1, 1 << M):
        masks_by_k[mask.bit_count()].append(mask)

    sub_h = hcost[np.ix_(rem, rem)]
    sub_u = unary_cost[rem, :]

    for k in range(1, M): # k items chosen from rem -> current pos = k, next pos = k+1
        masks = np.array(masks_by_k[k], dtype=np.int32)
        dp_cur = dp[masks] # (L, M)
        for nxt in range(M):
            valid = (masks & (1 << nxt)) == 0
            if not np.any(valid):
                continue
            v_masks = masks[valid]
            nxt_masks = v_masks | (1 << nxt)
            # best prev for each v_mask
            cand = dp_cur[valid] + sub_h[:, nxt][None, :] + sub_u[nxt, k + 1]
            best_prev = np.argmin(cand, axis=1)
            best_val = cand[np.arange(len(v_masks)), best_prev]
            improve = best_val < dp[nxt_masks, nxt]
            if np.any(improve):
                upd_m = nxt_masks[improve]
                dp[upd_m, nxt] = best_val[improve]
                parent[upd_m, nxt] = best_prev[improve]

    full_mask = (1 << M) - 1
    if end_idx is not None:
        last_j = rem.index(end_idx)
    else:
        last_j = int(np.argmin(dp[full_mask]))
    
    # Backtrack
    order_rem = []
    cur_m = full_mask
    cur_j = last_j
    for _ in range(M):
        order_rem.append(rem[cur_j])
        prev_j = int(parent[cur_m, cur_j])
        cur_m ^= (1 << cur_j)
        cur_j = prev_j
    order_rem.reverse()
    return [start_idx] + order_rem

# Find exact red-line start_idx (col 1) and right-margin end_idx (col 16, where right edge is completely cream blank!) for each row!
start_idxs = {}
end_idxs = {}
for r in range(5):
    ps = rows_patches[r]
    # Red vertical line piece: max count of R - G > 30 around x=47!
    red_scores = [((p[2:-2, 44:51, 2].astype(int) - p[2:-2, 44:51, 1].astype(int)) > 30).sum() for p in ps]
    start_idxs[r] = int(np.argmax(red_scores))
    # Rightmost piece (col 16): blue ruled lines stop BEFORE col 94, AND no handwriting crosses col 94 into blank col 17!
    right_nonbg = [(np.abs(p[2:-2, 92:95].astype(float) - bg).max(axis=-1) > 6).sum() for p in ps]
    zero_r = [k for k, v in enumerate(right_nonbg) if v == 0 and k != start_idxs[r]]
    print(f"Row {r}: start(red)={start_idxs[r]} (score={red_scores[start_idxs[r]]}), zero_right_edge={zero_r}")
    end_idxs[r] = zero_r[0] if len(zero_r) == 1 else None

hcosts = {r: row_horiz_cost(rows_patches[r]) for r in range(5)}
vcosts = {r: vert_pair_cost(rows_patches[r], rows_patches[r+1]) for r in range(4)}

# Initial independent exact DP per row
orders = {r: solve_row_exact(hcosts[r], start_idxs[r], None, end_idxs[r]) for r in range(5)}

# 3 sweeps of alternating exact DP incorporating vertical neighbors (weight 2.0 on vertical 96px edges)!
for sweep in range(3):
    for r in range(5):
        unary = np.zeros((16, 16), dtype=np.float64)
        if r > 0:
            # vcosts[r-1] has shape (16_top, 16_bot)
            for pos in range(16):
                top_piece = orders[r-1][pos]
                unary[:, pos] += 2.0 * vcosts[r-1][top_piece, :]
        if r < 4:
            for pos in range(16):
                bot_piece = orders[r+1][pos]
                unary[:, pos] += 2.0 * vcosts[r][:, bot_piece]
        orders[r] = solve_row_exact(hcosts[r], start_idxs[r], unary, end_idxs[r])

# Assemble full 1728 x 2232 page1.png!
page_letter = np.zeros((2232, 1728, 3), dtype=np.uint8)
y = 0
for r in range(4):
    b_left = blanks_480[2*r]
    b_right = blanks_480[2*r + 1]
    row_list = [b_left] + [rows_patches[r][k] for k in orders[r]] + [b_right]
    page_letter[y:y+480, :] = np.concatenate(row_list, axis=1)
    y += 480

row4_list = [blanks_312[0]] + [rows_patches[4][k] for k in orders[4]] + [blanks_312[1]]
page_letter[1920:2232, :] = np.concatenate(row4_list, axis=1)
cv2.imwrite("page1.png", page_letter)
print("Wrote page1.png!")
