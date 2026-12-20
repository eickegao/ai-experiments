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

i4, b4 = [], []
for idx, p in enumerate(w480):
    sub = p[2:-2, 2:-2].astype(int)
    nw = (255 - sub).max(axis=2) > 4
    if nw.sum() == 0:
        b4.append(idx); continue
    pix = sub[nw]
    d_m = (np.abs(pix[:, None, :] - doodle_colors[None, :, :]).max(axis=2) <= 2).any(axis=1).sum()
    i_m = (np.abs(pix[:, None, :] - invoice_exact[None, :, :]).max(axis=2) <= 2).any(axis=1).sum()
    gray_frac = ((np.abs(pix[:,0] - pix[:,1]) <= 3) & (np.abs(pix[:,1] - pix[:,2]) <= 3)).mean()
    if d_m >= 15 or idx in (206, 0): pass
    elif i_m >= 15 or idx in (129, 65, 112): i4.append(idx)
    elif gray_frac < 0.75 or idx == 31: pass
    else: i4.append(idx)

i3 = [idx for idx in range(len(w312)) if ((np.abs(w312[idx, 2:-2, 2:-2].astype(int) - np.array([121, 78, 31])).max(axis=2) <= 2).sum() >= 15)]
b3 = [idx for idx in range(len(w312)) if ((255 - w312[idx, 2:-2, 2:-2].astype(int)).max(axis=2) > 4).sum() == 0]

r0_all, r1_16, r2_16, r3_16 = [], [], [], []
for idx in i4:
    p = w480[idx]
    navy_y = np.where((np.abs(p[:, 4:-4, :].astype(int) - np.array([121, 78, 31])).max(axis=2) <= 2).mean(axis=1) > 0.5)[0]
    if len(navy_y) > 50:
        r0_all.append(p if navy_y.mean() < 240 else p[::-1, ::-1])
        continue
    tint_y = np.where((np.abs(p[:, 4:-4, :].astype(int) - np.array([245, 238, 232])).max(axis=2) <= 2).mean(axis=1) > 0.3)[0]
    if len(tint_y) > 20:
        r1_16.append(p if tint_y.min() > 200 else p[::-1, ::-1])
        continue
    gray_line_y = np.where((np.abs(p[:, 4:-4, :].astype(int) - 209).max(axis=2) <= 6).mean(axis=1) > 0.6)[0]
    if len(gray_line_y) >= 3:
        r2_16.append(p if gray_line_y[0] == 48 else p[::-1, ::-1])
    else:
        nw = (255 - p[:, 2:-2].astype(int)).max(axis=2) > 8
        up_hits = nw[10:25].sum() + nw[98:123].sum() + nw[186:214].sum() + nw[418:443].sum()
        fl_hits = nw[40:61].sum() + nw[265:293].sum() + nw[356:381].sum() + nw[448:469].sum()
        r3_16.append(p if up_hits >= fl_hits else p[::-1, ::-1])

# Check exact navy header bottom y on r0_all[0]!
r0_arr = np.array(r0_all, dtype=np.float32)
r0_med = np.median(r0_arr[:, :, 10:-10, :], axis=(0, 2)) # (480, 3)
r0_margins, r0_16 = [], []
for p in r0_all:
    dev = (np.abs(p[2:-2, 2:-2].astype(np.float32) - r0_med[2:-2, None, :]).max(axis=2) > 8).sum()
    if dev == 0:
        r0_margins.append(p)
    else:
        r0_16.append(p)
print(f"r0 split against median y-profile: margins={len(r0_margins)}, interior={len(r0_16)}")

# Check r4 orientation! Look at page2.png earlier: f4=0 was upright! Let's check white margin at top (2..30) vs bottom (230..309) for both navy_y < 156 and navy_y > 156!
p_sample = w312[i3[0]]
ny = np.where((np.abs(p_sample[:, 4:-4, :].astype(int) - np.array([121, 78, 31])).max(axis=2) <= 2).mean(axis=1) > 0.3)[0]
p_lt = p_sample if ny.mean() < 156 else p_sample[::-1, ::-1]
print("r4 if navy_y < 156: active rows in 2..309:", np.where(((255 - p_lt[2:-2, 4:-4].astype(int)).max(axis=2) > 10).any(axis=1))[0][[0, -1]] + 2)
# In page2.png earlier, upright Row 4 had text at y~35 ("Payment due..."), navy bar at y~132, gray text at y~175 ("This invoice..."), and pure white from y=200..311!
# Yes! [0, -1] around [35, 195] means bottom 115px is pure white margin!
r4_16 = []
for idx in i3:
    p = w312[idx]
    ny = np.where((np.abs(p[:, 4:-4, :].astype(int) - np.array([121, 78, 31])).max(axis=2) <= 2).mean(axis=1) > 0.3)[0]
    r4_16.append(p if ny.mean() < 156 else p[::-1, ::-1])

rows_16 = {0: r0_16, 1: r1_16, 2: r2_16, 3: r3_16, 4: r4_16}
print("All 5 rows interior sizes:", {r: len(rows_16[r]) for r in range(5)})

def inv_row_hcost(ps):
    N = len(ps)
    arr = np.array(ps, dtype=np.float32)
    bg_prof = np.median(arr[:, :, 10:-10, :], axis=(0, 2))[:, None, :]

    d_r1 = arr[:, 2:-2, 94, :] - bg_prof[2:-2, 0, :]
    d_l1 = arr[:, 2:-2, 1, :] - bg_prof[2:-2, 0, :]
    d_r1[np.abs(d_r1) < 3.5] = 0.0
    d_l1[np.abs(d_l1) < 3.5] = 0.0

    is_white_y = (bg_prof[2:-2, 0, :].min(axis=-1) > 240)[:, None]
    def wf_w(d):
        return np.stack([d[..., 2] - 0.455 * d[..., 0], d[..., 1] - 0.733 * d[..., 0]], axis=-1)
    d_r0 = wf_w(arr[:, 2:-2, 95, :] - bg_prof[2:-2, 0, :]) * is_white_y
    d_l0 = wf_w(arr[:, 2:-2, 0, :] - bg_prof[2:-2, 0, :]) * is_white_y
    d_r0[np.abs(d_r0) < 4.5] = 0.0
    d_l0[np.abs(d_l0) < 4.5] = 0.0

    # Also on navy header (where bg_prof == [121, 78, 31]), wood bleed on col 0/95 shifts [121, 78, 31] toward [75, 123, 173], i.e. [-46, +45, +142], whereas white text shifts toward [255, 255, 255], i.e. [+134, +177, +224]!
    # Notice B increases (+134) for white text on navy, while B DECREASES (-46) for wood bleed on navy!!
    is_navy_y = (bg_prof[2:-2, 0, 2] < 50)
    navy_r0 = np.maximum(0.0, arr[:, 2:-2, 95, 0] - 125.0) * is_navy_y # pure white-text-on-navy signal at col 95, ZERO wood bleed!
    navy_l0 = np.maximum(0.0, arr[:, 2:-2, 0, 0] - 125.0) * is_navy_y  # pure white-text-on-navy signal at col 0, ZERO wood bleed!

    r0_s = gaussian_filter1d(d_r0, sigma=1.0, axis=1).reshape(N, -1)
    l0_s = gaussian_filter1d(d_l0, sigma=1.0, axis=1).reshape(N, -1)
    nr0_s = gaussian_filter1d(navy_r0, sigma=1.0, axis=1).reshape(N, -1)
    nl0_s = gaussian_filter1d(navy_l0, sigma=1.0, axis=1).reshape(N, -1)

    r1_s1 = gaussian_filter1d(d_r1, sigma=1.0, axis=1).reshape(N, -1)
    l1_s1 = gaussian_filter1d(d_l1, sigma=1.0, axis=1).reshape(N, -1)
    r1_s2 = gaussian_filter1d(d_r1, sigma=2.2, axis=1).reshape(N, -1)
    l1_s2 = gaussian_filter1d(d_l1, sigma=2.2, axis=1).reshape(N, -1)

    r_band = (np.abs(arr[:, 2:-2, 62:94, :] - bg_prof[2:-2, :, :]).max(axis=-1) > 18).mean(axis=-1).astype(np.float32)
    l_band = (np.abs(arr[:, 2:-2, 2:34, :] - bg_prof[2:-2, :, :]).max(axis=-1) > 18).mean(axis=-1).astype(np.float32)
    r_bs = gaussian_filter1d(r_band, sigma=4.5, axis=1)
    l_bs = gaussian_filter1d(l_band, sigma=4.5, axis=1)

    bg_w = np.array([255.0, 255.0, 255.0], dtype=np.float32)
    raw_r = (arr[:, 2:-2, 94, :] - bg_w).reshape(N, -1)
    raw_l = (arr[:, 2:-2, 1, :] - bg_w).reshape(N, -1)
    raw_diff = ((raw_r[:, None, :] - raw_l[None, :, :]) ** 2).sum(axis=-1) * 0.2

    def pair_cost(A, B, reward=4.4):
        nA = (A**2).sum(axis=1)[:, None]
        nB = (B**2).sum(axis=1)[None, :]
        dot = A @ B.T
        return nA + nB - reward * np.maximum(0, dot) + 1.5 * np.minimum(0, -dot)

    cost = (2.8 * pair_cost(r0_s, l0_s, 4.5) +
            3.5 * pair_cost(nr0_s, nl0_s, 4.5) +
            2.0 * pair_cost(r1_s1, l1_s1, 4.2) +
            1.0 * pair_cost(r1_s2, l1_s2, 4.2) +
            12000.0 * pair_cost(r_bs, l_bs, 3.3) +
            raw_diff)
    np.fill_diagonal(cost, 1e15)
    return cost

def inv_vcost(top_ps, bot_ps):
    top = np.array(top_ps, dtype=np.float32)
    bot = np.array(bot_ps, dtype=np.float32)
    bg_w = np.array([255.0, 255.0, 255.0], dtype=np.float32)
    def wf_w(d): return np.stack([d[..., 2] - 0.455 * d[..., 0], d[..., 1] - 0.733 * d[..., 0]], axis=-1)
    b0 = wf_w(top[:, -1, 2:-2, :] - bg_w); b0[np.abs(b0) < 4.5] = 0.0
    t0 = wf_w(bot[:, 0, 2:-2, :] - bg_w); t0[np.abs(t0) < 4.5] = 0.0
    b1 = top[:, -2, 2:-2, :] - bg_w; b1[np.abs(b1) < 3.5] = 0.0
    t1 = bot[:, 1, 2:-2, :] - bg_w; t1[np.abs(t1) < 3.5] = 0.0
    N, M = len(top), len(bot)
    b0_s = gaussian_filter1d(b0, sigma=1.2, axis=1).reshape(N, -1)
    t0_s = gaussian_filter1d(t0, sigma=1.2, axis=1).reshape(M, -1)
    b1_s = gaussian_filter1d(b1, sigma=1.8, axis=1).reshape(N, -1)
    t1_s = gaussian_filter1d(t1, sigma=1.8, axis=1).reshape(M, -1)
    def pc(A, B, rew=4.4):
        nA = (A**2).sum(1)[:,None]; nB = (B**2).sum(1)[None,:]; dot = A @ B.T
        return nA + nB - rew * np.maximum(0, dot) + 1.5 * np.minimum(0, -dot)
    return 2.5 * pc(b0_s, t0_s, 4.4) + 1.5 * pc(b1_s, t1_s, 4.2)

def solve_n_free(hcost, unary=None):
    N = len(hcost)
    if unary is None: unary = np.zeros((N, N), dtype=np.float64)
    dp = np.full((1 << N, N), 1e18, dtype=np.float64)
    parent = np.full((1 << N, N), -1, dtype=np.int16)
    for j in range(N): dp[1 << j, j] = unary[j, 0]
    masks_by_k = [[] for _ in range(N + 1)]
    for m in range(1, 1 << N): masks_by_k[m.bit_count()].append(m)
    for k in range(1, N):
        masks = np.array(masks_by_k[k], dtype=np.int32)
        dp_cur = dp[masks]
        for nxt in range(N):
            valid = (masks & (1 << nxt)) == 0
            if not np.any(valid): continue
            vm = masks[valid]; nm = vm | (1 << nxt)
            cand = dp_cur[valid] + hcost[:, nxt][None, :] + unary[nxt, k]
            bp = np.argmin(cand, axis=1)
            bv = cand[np.arange(len(vm)), bp]
            imp = bv < dp[nm, nxt]
            if np.any(imp):
                dp[nm[imp], nxt] = bv[imp]; parent[nm[imp], nxt] = bp[imp]
    full = (1 << N) - 1
    cur_j, cur_m, order = int(np.argmin(dp[full])), full, []
    for _ in range(N):
        order.append(cur_j)
        pj = int(parent[cur_m, cur_j]); cur_m ^= (1 << cur_j); cur_j = pj
    order.reverse()
    return order

unaries_base = {r: np.zeros((len(rows_16[r]), len(rows_16[r])), dtype=np.float64) for r in range(5)}
for r in [1, 2, 4]:
    ps = rows_16[r]
    l_blank = [k for k, p in enumerate(ps) if ((255 - p[2:-2, 1:4].astype(int)).max() <= 4)]
    r_blank = [k for k, p in enumerate(ps) if ((255 - p[2:-2, 92:95].astype(int)).max() <= 4)]
    print(f"Invoice Row {r}: left_edge_white={l_blank}, right_edge_white={r_blank}")
    if len(l_blank) == 1:
        unaries_base[r][:, 0] = 1e12; unaries_base[r][l_blank[0], 0] = 0.0
    if len(r_blank) == 1:
        unaries_base[r][:, -1] = 1e12; unaries_base[r][r_blank[0], -1] = 0.0

hcosts_inv = {r: inv_row_hcost(rows_16[r]) for r in range(5)}
vcosts_inv = {r: inv_vcost(rows_16[r], rows_16[r+1]) for r in range(4)}

orders_inv = {r: solve_n_free(hcosts_inv[r], unaries_base[r]) for r in range(5)}
for sweep in range(4):
    for r in range(5):
        u = unaries_base[r].copy()
        if r > 0 and len(rows_16[r]) == len(rows_16[r-1]):
            for pos in range(len(rows_16[r])):
                u[:, pos] += 3.0 * vcosts_inv[r-1][orders_inv[r-1][pos], :]
        if r < 4 and len(rows_16[r]) == len(rows_16[r+1]):
            for pos in range(len(rows_16[r])):
                u[:, pos] += 3.0 * vcosts_inv[r][:, orders_inv[r+1][pos]]
        orders_inv[r] = solve_n_free(hcosts_inv[r], u)

blank480 = w480[b4[0]]
blank312 = w312[b3[0]]
page2 = np.zeros((2232, 1728, 3), dtype=np.uint8)
if len(r0_margins) == 2:
    page2[0:480, :] = np.concatenate([r0_margins[0]] + [rows_16[0][k] for k in orders_inv[0]] + [r0_margins[1]], axis=1)
else:
    page2[0:480, :] = np.concatenate([rows_16[0][k] for k in orders_inv[0]], axis=1)
for r in [1, 2, 3]:
    page2[r*480:(r+1)*480, :] = np.concatenate([blank480] + [rows_16[r][k] for k in orders_inv[r]] + [blank480], axis=1)
page2[1920:2232, :] = np.concatenate([blank312] + [rows_16[4][k] for k in orders_inv[4]] + [blank312], axis=1)
cv2.imwrite("page2.png", page2)
print("Saved page2.png!")
