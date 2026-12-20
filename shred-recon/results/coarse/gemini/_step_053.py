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

# Split i4 into r0 (18), r1 (16), r2 (16), r3 (16) and upright EVERY piece!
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
        # Upright bands in r3 are {(9,36), (97,124), (185,215), (417,444)}; flipped has {(29..62), (264..294), (355..382), (443..470)}
        nw = (255 - p[:, 2:-2].astype(int)).max(axis=2) > 8
        up_hits = nw[10:25].sum() + nw[98:123].sum() + nw[186:214].sum() + nw[418:443].sum()
        fl_hits = nw[40:61].sum() + nw[265:293].sum() + nw[356:381].sum() + nw[448:469].sum()
        r3_16.append(p if up_hits >= fl_hits else p[::-1, ::-1])

# Check which orientation of r4 (navy_y=130..134 vs 177..181) is upright!
# In page2.png earlier, f4=0 had upright text ("Payment due..." at top, navy line in middle, "This invoice..." below navy line, and ~100px white margin at bottom of page)!
# If bottom ~80px (y=232..310) is pure white, navy line is at y=130..134! Let's verify!
r4_16 = []
for idx in i3:
    p = w312[idx]
    navy_y = np.where((np.abs(p[:, 4:-4, :].astype(int) - np.array([121, 78, 31])).max(axis=2) <= 2).mean(axis=1) > 0.3)[0]
    # Check white margin thickness at top (0..30) vs bottom (280..310) when navy_y is 130..134!
    p_cand = p if navy_y.mean() < 156 else p[::-1, ::-1]
    r4_16.append(p_cand)

print("r4_16[0] non-white rows:", np.where(((255 - r4_16[0][:, 4:-4].astype(int)).max(axis=2) > 10).any(axis=1))[0][[0, -1]])

# Check if r0_all (18 pieces) has 2 pure-margin pieces (zero text inside navy y=2..210 AND zero text inside white y=220..478)!
r0_margins, r0_16 = [], []
for p in r0_all:
    navy_text = (np.abs(p[2:205, 2:-2].astype(int) - np.array([121, 78, 31])).max(axis=2) > 6).sum()
    white_text = ((255 - p[225:478, 2:-2].astype(int)).max(axis=2) > 6).sum()
    if navy_text == 0 and white_text == 0:
        r0_margins.append(p)
    else:
        r0_16.append(p)
print(f"r0 split: margins={len(r0_margins)}, interior={len(r0_16)}")

rows_16 = {0: r0_16, 1: r1_16, 2: r2_16, 3: r3_16, 4: r4_16}

# Now compute horizontal cost for each 16-piece row subtracting row median y-profile (so uniform navy bar / table tint / gray rules don't correlate blank columns with text columns, while text & borders match crisply)!
def inv_row_hcost(ps, r_idx):
    arr = np.array(ps, dtype=np.float32) # (16, H, 96, 3)
    bg_prof = np.median(arr[:, :, 10:-10, :], axis=(0, 2))[:, None, :] # (H, 1, 3)
    
    # Note: on navy header (y=0..215 of row 0), text is BRIGHTer than navy [121,78,31], and wood bleed on col 0/95 is [75,123,173] (R=173 > 31)!
    # So on Row 0 navy region, use col 94 and col 1 (ZERO wood bleed!) heavily, plus wood-free on white regions!
    d_r1 = arr[:, 1:-1, 94, :] - bg_prof[1:-1, 0, :]
    d_l1 = arr[:, 1:-1, 1, :] - bg_prof[1:-1, 0, :]
    d_r1[np.abs(d_r1) < 3.5] = 0.0
    d_l1[np.abs(d_l1) < 3.5] = 0.0

    # Wood-free on white regions (where bg_prof == 255)
    is_white_y = (bg_prof[1:-1, 0, :].min(axis=-1) > 240)[:, None]
    def wf_w(d):
        return np.stack([d[..., 2] - 0.455 * d[..., 0], d[..., 1] - 0.733 * d[..., 0]], axis=-1)
    d_r0 = wf_w(arr[:, 1:-1, 95, :] - bg_prof[1:-1, 0, :]) * is_white_y
    d_l0 = wf_w(arr[:, 1:-1, 0, :] - bg_prof[1:-1, 0, :]) * is_white_y
    d_r0[np.abs(d_r0) < 4.5] = 0.0
    d_l0[np.abs(d_l0) < 4.5] = 0.0

    N = len(arr)
    r0_s = gaussian_filter1d(d_r0, sigma=1.0, axis=1).reshape(N, -1)
    l0_s = gaussian_filter1d(d_l0, sigma=1.0, axis=1).reshape(N, -1)
    r1_s1 = gaussian_filter1d(d_r1, sigma=1.0, axis=1).reshape(N, -1)
    l1_s1 = gaussian_filter1d(d_l1, sigma=1.0, axis=1).reshape(N, -1)
    r1_s2 = gaussian_filter1d(d_r1, sigma=2.2, axis=1).reshape(N, -1)
    l1_s2 = gaussian_filter1d(d_l1, sigma=2.2, axis=1).reshape(N, -1)

    # Wide text-band presence (32px strip near right edge vs 32px strip near left edge, smoothed by sigma=5)!
    # This makes words on the SAME line ("Bluebird" -> " Plumbing" -> " Co.", "Marigold" -> " Bakery") chain together cleanly instead of interleaving blank gaps!
    r_band = (np.abs(arr[:, 1:-1, 62:94, :] - bg_prof[1:-1, :, :]).max(axis=-1) > 18).mean(axis=-1).astype(np.float32)
    l_band = (np.abs(arr[:, 1:-1, 2:34, :] - bg_prof[1:-1, :, :]).max(axis=-1) > 18).mean(axis=-1).astype(np.float32)
    r_bs = gaussian_filter1d(r_band, sigma=5.0, axis=1)
    l_bs = gaussian_filter1d(l_band, sigma=5.0, axis=1)

    # Also raw border continuity (table tint / gray rules / navy footer line stopping at col 1 left and col 16 right)!
    bg_w = np.array([255.0, 255.0, 255.0], dtype=np.float32)
    raw_r = (arr[:, 1:-1, 94, :] - bg_w).reshape(N, -1)
    raw_l = (arr[:, 1:-1, 1, :] - bg_w).reshape(N, -1)
    raw_diff = ((raw_r[:, None, :] - raw_l[None, :, :]) ** 2).sum(axis=-1) * 0.15

    def pair_cost(A, B, reward=4.2):
        nA = (A**2).sum(axis=1)[:, None]
        nB = (B**2).sum(axis=1)[None, :]
        dot = A @ B.T
        return nA + nB - reward * np.maximum(0, dot) + 1.5 * np.minimum(0, -dot)

    cost = (2.5 * pair_cost(r0_s, l0_s, 4.4) +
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
    b0 = wf_w(top[:, -1, 1:-1, :] - bg_w); b0[np.abs(b0) < 4.5] = 0.0
    t0 = wf_w(bot[:, 0, 1:-1, :] - bg_w); t0[np.abs(t0) < 4.5] = 0.0
    b1 = top[:, -2, 1:-1, :] - bg_w; b1[np.abs(b1) < 3.5] = 0.0
    t1 = bot[:, 1, 1:-1, :] - bg_w; t1[np.abs(t1) < 3.5] = 0.0
    N, M = len(top), len(bot)
    b0_s = gaussian_filter1d(b0, sigma=1.2, axis=1).reshape(N, -1)
    t0_s = gaussian_filter1d(t0, sigma=1.2, axis=1).reshape(M, -1)
    b1_s = gaussian_filter1d(b1, sigma=1.8, axis=1).reshape(N, -1)
    t1_s = gaussian_filter1d(t1, sigma=1.8, axis=1).reshape(M, -1)
    def pc(A, B, rew=4.2):
        nA = (A**2).sum(1)[:,None]; nB = (B**2).sum(1)[None,:]; dot = A @ B.T
        return nA + nB - rew * np.maximum(0, dot) + 1.5 * np.minimum(0, -dot)
    return 2.5 * pc(b0_s, t0_s, 4.2) + 1.5 * pc(b1_s, t1_s, 4.0)

# Exact Held-Karp DP for N=16 items with NO fixed start needed (or fixed start/end when unique!)
# Wait: 2^16 * 16 = 1,048,576 states -> vectorized in numpy takes ~0.18 seconds per row!!
def solve_16_free(hcost, unary=None):
    N = 16
    if unary is None: unary = np.zeros((N, N), dtype=np.float64)
    dp = np.full((1 << N, N), 1e18, dtype=np.float64)
    parent = np.full((1 << N, N), -1, dtype=np.int16)
    for j in range(N):
        dp[1 << j, j] = unary[j, 0]
    masks_by_k = [[] for _ in range(N + 1)]
    for m in range(1, 1 << N):
        masks_by_k[m.bit_count()].append(m)
    for k in range(1, N):
        masks = np.array(masks_by_k[k], dtype=np.int32)
        dp_cur = dp[masks]
        for nxt in range(N):
            valid = (masks & (1 << nxt)) == 0
            if not np.any(valid): continue
            vm = masks[valid]
            nm = vm | (1 << nxt)
            cand = dp_cur[valid] + hcost[:, nxt][None, :] + unary[nxt, k]
            bp = np.argmin(cand, axis=1)
            bv = cand[np.arange(len(vm)), bp]
            imp = bv < dp[nm, nxt]
            if np.any(imp):
                dp[nm[imp], nxt] = bv[imp]
                parent[nm[imp], nxt] = bp[imp]
    full = (1 << N) - 1
    cur_j = int(np.argmin(dp[full]))
    cur_m = full
    order = []
    for _ in range(N):
        order.append(cur_j)
        pj = int(parent[cur_m, cur_j])
        cur_m ^= (1 << cur_j)
        cur_j = pj
    order.reverse()
    return order

# Find left-margin (col 1) and right-margin (col 16) anchors in rows 1, 2, 4 where horizontal bars start/stop!
unaries_base = {r: np.zeros((16, 16), dtype=np.float64) for r in range(5)}
for r in [1, 2, 4]:
    ps = rows_16[r]
    # In r1 (table tint y=256..336), r2 (gray lines y=48..433), r4 (navy line y=130..134):
    # col 1 has pure white on its left edge (cols 1..3), col 16 has pure white on its right edge (cols 92..94)!
    l_blank = [k for k, p in enumerate(ps) if ((255 - p[:, 1:4].astype(int)).max() <= 4)]
    r_blank = [k for k, p in enumerate(ps) if ((255 - p[:, 92:95].astype(int)).max() <= 4)]
    print(f"Invoice Row {r}: left_edge_white={l_blank}, right_edge_white={r_blank}")
    if len(l_blank) == 1:
        unaries_base[r][:, 0] = 1e12
        unaries_base[r][l_blank[0], 0] = 0.0
    if len(r_blank) == 1:
        unaries_base[r][:, 15] = 1e12
        unaries_base[r][r_blank[0], 15] = 0.0

hcosts_inv = {r: inv_row_hcost(rows_16[r], r) for r in range(5)}
vcosts_inv = {r: inv_vcost(rows_16[r], rows_16[r+1]) for r in range(4)}

orders_inv = {r: solve_16_free(hcosts_inv[r], unaries_base[r]) for r in range(5)}
for sweep in range(3):
    for r in range(5):
        u = unaries_base[r].copy()
        if r > 0:
            for pos in range(16):
                u[:, pos] += 3.0 * vcosts_inv[r-1][orders_inv[r-1][pos], :]
        if r < 4:
            for pos in range(16):
                u[:, pos] += 3.0 * vcosts_inv[r][:, orders_inv[r+1][pos]]
        orders_inv[r] = solve_16_free(hcosts_inv[r], u)

blank480 = w480[b4[0]]
blank312 = w312[b3[0]]
page2 = np.zeros((2232, 1728, 3), dtype=np.uint8)
page2[0:480, :] = np.concatenate([r0_margins[0]] + [rows_16[0][k] for k in orders_inv[0]] + [r0_margins[1]], axis=1)
for r in [1, 2, 3]:
    page2[r*480:(r+1)*480, :] = np.concatenate([blank480] + [rows_16[r][k] for k in orders_inv[r]] + [blank480], axis=1)
page2[1920:2232, :] = np.concatenate([blank312] + [rows_16[4][k] for k in orders_inv[4]] + [blank312], axis=1)
cv2.imwrite("page2.png", page2)
print("Saved exact Held-Karp page2.png!")
