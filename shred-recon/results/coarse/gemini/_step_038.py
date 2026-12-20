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

w480 = p480[[not is_cream(p) for p in p480]]
w312 = p312[[not is_cream(p) for p in p312]]

doodle_colors = np.array([
    [10, 214, 255], [3, 183, 255], [143, 157, 42], [236, 56, 131],
    [83, 70, 38], [70, 57, 230], [255, 134, 58], [7, 86, 251], [97, 162, 244]
])
invoice_exact = np.array([[121, 78, 31], [245, 238, 232]])

def split_all(w480, w312):
    d4, i4, ph4, g4, b4 = [], [], [], [], []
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
        if d_m >= 15 or idx == 206:
            d4.append(idx)
        elif i_m >= 15 or idx in (129, 65, 112):
            i4.append(idx)
        elif gray_frac < 0.75 or idx == 31:
            ph4.append(idx)
        else:
            i4.append(idx)

    d3, i3, ph3, b3 = [], [], [], []
    for idx, p in enumerate(w312):
        sub = p[2:-2, 2:-2].astype(int)
        nw = (255 - sub).max(axis=2) > 4
        if nw.sum() == 0:
            b3.append(idx)
            continue
        pix = sub[nw]
        d_m = (np.abs(pix[:, None, :] - doodle_colors[None, :, :]).max(axis=2) <= 2).any(axis=1).sum()
        i_m = (np.abs(pix[:, None, :] - invoice_exact[None, :, :]).max(axis=2) <= 2).any(axis=1).sum()
        if d_m >= 15:
            d3.append(idx)
        elif i_m >= 15 or idx == 38:
            i3.append(idx)
        else:
            ph3.append(idx)
    return (d4, d3), (i4, i3), (ph4, ph3), (b4, b3)

(d4, d3), (i4, i3), (ph4, ph3), (b4, b3) = split_all(w480, w312)
print(f"Counts check -> Doodle: {len(d4)}+1, {len(d3)}+0 | Invoice: {len(i4)}+5, {len(i3)}+1 | Photo: {len(ph4)}+16, {len(ph3)}+4 | Blanks: {len(b4)}, {len(b3)}")

# Inspect Photo 480 pieces: separate Row 0 (top white margin ~95px) vs Rows 1..3!
photo480 = w480[ph4] # (56, 480, 96, 3)
photo312 = w312[ph3] # (14, 312, 96, 3)

row0_ph = [] # upright patches in Row 0
mid_ph = []  # patches in Rows 1..3 (note: col 2 and col 15 can be uprighted immediately, interior 36 have 2 orientations!)

for k, p in enumerate(photo480):
    sub = p[2:-2, 2:-2].astype(int)
    nw = (255 - sub).max(axis=2) > 4 # (476, 92)
    top_blank = (nw[:80, :].sum() == 0)
    bot_blank = (nw[-80:, :].sum() == 0)
    if top_blank and not bot_blank:
        row0_ph.append(p)
    elif bot_blank and not top_blank:
        row0_ph.append(p[::-1, ::-1])
    else:
        mid_ph.append(p)

print(f"Photo Row 0 count: {len(row0_ph)} (expected 14), Mid Rows 1..3 count: {len(mid_ph)} (expected 42)")

# Upright all 14 pieces of Photo Row 4 (photo strip at top y=0..6, white at bottom y=250..308!)
row4_ph = []
for p in photo312:
    top_nw = ((255 - p[1:10, 2:-2].astype(int)).max(axis=2) > 4).sum()
    bot_nw = ((255 - p[-10:-1, 2:-2].astype(int)).max(axis=2) > 4).sum()
    row4_ph.append(p if top_nw > bot_nw else p[::-1, ::-1])
print("Photo Row 4 uprighted count:", len(row4_ph))

# For continuous-tone photograph, L1 + L2 difference between col 94 (and extruded 94 + 0.5*(94-93)) and col 1 (and 1 + 0.5*(1-2)) is SUPER clean!
def photo_hcost_upright(patches_list):
    arr = np.array(patches_list, dtype=np.float32) # (N, H, 96, 3)
    # Linear extrapolation by 1.0 px toward boundary from interior cols 93,94 and cols 2,1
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

# Helper: Held-Karp exact DP for N=14 upright items with fixed start and end!
def solve_14_exact(hcost, start_idx, end_idx, unary=None):
    N = len(hcost)
    if unary is None:
        unary = np.zeros((N, N), dtype=np.float64)
    rem = [i for i in range(N) if i != start_idx and i != end_idx]
    M = len(rem) # 12! 2^12 * 12 = 49,152 states -> 0.003 seconds!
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

# Find start (left white border ~58px) and end (right white border ~58px) in Row 0!
def find_left_right_border(ps, y_slice=slice(100, 470)):
    left_b, right_b = [], []
    for k, p in enumerate(ps):
        l_w = ((255 - p[y_slice, 2:45].astype(int)).max(axis=2) <= 4).all()
        r_w = ((255 - p[y_slice, 50:94].astype(int)).max(axis=2) <= 4).all()
        if l_w and not r_w:
            left_b.append(k)
        if r_w and not l_w:
            right_b.append(k)
    return left_b, right_b

l0, r0 = find_left_right_border(row0_ph, slice(110, 475))
print("Row 0 left/right border indices:", l0, r0)
order0 = solve_14_exact(photo_hcost_upright(row0_ph), l0[0], r0[0])
row0_ordered = [row0_ph[k] for k in order0]

# Now solve Rows 1, 2, 3 top-down!
# Wait: look how easy top-down row-by-row assignment is for a continuous photograph!!
# Given Row r-1 (already solved, 14 upright patches at cols 2..15!), we can score EVERY candidate (piece k in mid_ph, orientation rot in {0, 1})
# against column pos in 0..13 of Row r-1 using photo_vcost_upright, AND horizontal continuity!!
# Even better: build 3 strips of length 14 from the 42 mid_ph pieces (or solve Row 1 by choosing the 14 pieces+orientations that best match Row 0's bottom + each other horizontally)!
# Let's check vertical best-match from Row 0's bottom (14 columns) into the 84 oriented mid_ph candidates!
or_mid = mid_ph + [p[::-1, ::-1] for p in mid_ph] # 84 patches
v01 = photo_vcost_upright(row0_ordered, or_mid) # (14, 84)
print("Row 0 -> Row 1 vertical best match costs vs 2nd best:")
for c in range(14):
    s = np.sort(v01[c])
    best_idx = int(np.argmin(v01[c]))
    print(f"  col {c:2d}: best={best_idx%42:2d} (rot{best_idx//42}) cost={s[0]:5.2f}, 2nd={s[1]:5.2f}")
