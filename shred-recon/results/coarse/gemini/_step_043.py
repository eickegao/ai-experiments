import numpy as np
import cv2
import itertools
from scipy.ndimage import gaussian_filter1d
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

d4, i4, ph4, b4 = [], [], [], []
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

# ==========================================================
# PAGE 3: PHOTOGRAPH (with 48-way perm x flip check!)
# ==========================================================
photo480 = w480[ph4]
photo312 = w312[ph3]
row0_ph, mid_ph = [], []
for p in photo480:
    nw = (255 - p[2:-2, 2:-2].astype(int)).max(axis=2) > 4
    if nw[:80, :].sum() == 0: row0_ph.append(p)
    elif nw[-80:, :].sum() == 0: row0_ph.append(p[::-1, ::-1])
    else: mid_ph.append(p)

row4_ph = []
for p in photo312:
    top_nw = ((255 - p[1:10, 2:-2].astype(int)).max(axis=2) > 4).sum()
    bot_nw = ((255 - p[-10:-1, 2:-2].astype(int)).max(axis=2) > 4).sum()
    row4_ph.append(p if top_nw > bot_nw else p[::-1, ::-1])

def photo_hcost(arr):
    r_ext = 1.5 * arr[:, 2:-2, 94, :].astype(np.float32) - 0.5 * arr[:, 2:-2, 93, :].astype(np.float32)
    l_ext = 1.5 * arr[:, 2:-2, 1, :].astype(np.float32) - 0.5 * arr[:, 2:-2, 2, :].astype(np.float32)
    r_is_w = ((255 - arr[:, 100:-100, 50:94].astype(int)).max(axis=(1,2,3)) <= 4)
    l_is_w = ((255 - arr[:, 100:-100, 2:46].astype(int)).max(axis=(1,2,3)) <= 4)
    diff = np.abs(r_ext[:, None, :, :] - l_ext[None, :, :, :])
    cost = diff.mean(axis=(2, 3)) + 0.04 * (diff ** 2).mean(axis=(2, 3))
    cost[r_is_w, :] = 1e12
    cost[:, l_is_w] = 1e12
    return cost

def photo_vcost_up(top_list, bot_list):
    top = np.array(top_list, dtype=np.float32)
    bot = np.array(bot_list, dtype=np.float32)
    b_ext = 1.5 * top[:, -2, 2:-2, :] - 0.5 * top[:, -3, 2:-2, :]
    t_ext = 1.5 * bot[:, 1, 2:-2, :] - 0.5 * bot[:, 2, 2:-2, :]
    diff = np.abs(b_ext[:, None, :, :] - t_ext[None, :, :, :])
    return diff.mean(axis=(2, 3)) + 0.04 * (diff ** 2).mean(axis=(2, 3))

def build_strips_exact(N, hcost, num_rows, width):
    def flip_s(s): return s + N if s < N else s - N
    def flip_c(ch): return [flip_s(s) for s in reversed(ch)]
    def can_pack(lens):
        bins = [0] * num_rows
        for l in sorted(lens, reverse=True):
            ok = False
            for b in range(num_rows):
                if bins[b] + l <= width:
                    bins[b] += l; ok = True; break
            if not ok: return False
        return True
    chains = [[i] for i in range(N)]
    while len(chains) > num_rows:
        best_val, best_m = 1e18, None
        lens = [len(c) for c in chains]
        for i in range(len(chains)):
            for j in range(i + 1, len(chains)):
                if lens[i] + lens[j] > width: continue
                nl = [lens[k] for k in range(len(chains)) if k != i and k != j] + [lens[i] + lens[j]]
                if not can_pack(nl): continue
                for ci in (chains[i], flip_c(chains[i])):
                    for cj in (chains[j], flip_c(chains[j])):
                        v1 = hcost[ci[-1], cj[0]]
                        if v1 < best_val: best_val, best_m = v1, (i, j, ci + cj)
                        v2 = hcost[cj[-1], ci[0]]
                        if v2 < best_val: best_val, best_m = v2, (i, j, cj + ci)
        if best_m is None: break
        i, j, m = best_m
        chains = [chains[k] for k in range(len(chains)) if k != i and k != j] + [m]
    return chains

def solve_k_exact(hcost, start_idx=None, end_idx=None, unary=None):
    N = len(hcost)
    if unary is None: unary = np.zeros((N, N), dtype=np.float64)
    if start_idx is not None and end_idx is not None:
        rem = [i for i in range(N) if i != start_idx and i != end_idx]
        M = len(rem)
        dp = np.full((1 << M, M), 1e18, dtype=np.float64)
        parent = np.full((1 << M, M), -1, dtype=np.int16)
        for j in range(M): dp[1 << j, j] = hcost[start_idx, rem[j]] + unary[rem[j], 1]
        masks_by_k = [[] for _ in range(M + 1)]
        for m in range(1, 1 << M): masks_by_k[m.bit_count()].append(m)
        sub_h, sub_u = hcost[np.ix_(rem, rem)], unary[rem, :]
        for k in range(1, M):
            masks = np.array(masks_by_k[k], dtype=np.int32)
            dp_cur = dp[masks]
            for nxt in range(M):
                valid = (masks & (1 << nxt)) == 0
                if not np.any(valid): continue
                vm = masks[valid]; nm = vm | (1 << nxt)
                cand = dp_cur[valid] + sub_h[:, nxt][None, :] + sub_u[nxt, k + 1]
                bp = np.argmin(cand, axis=1)
                bv = cand[np.arange(len(vm)), bp]
                imp = bv < dp[nm, nxt]
                if np.any(imp):
                    dp[nm[imp], nxt] = bv[imp]; parent[nm[imp], nxt] = bp[imp]
        full = (1 << M) - 1
        fc = dp[full] + np.array([hcost[rem[j], end_idx] for j in range(M)]) + unary[end_idx, N - 1]
        cur_j, cur_m, order_rem = int(np.argmin(fc)), full, []
        for _ in range(M):
            order_rem.append(rem[cur_j])
            pj = int(parent[cur_m, cur_j]); cur_m ^= (1 << cur_j); cur_j = pj
        order_rem.reverse()
        return [start_idx] + order_rem + [end_idx]

N_mid = 42
or_mid = np.array(mid_ph + [p[::-1, ::-1] for p in mid_ph])
hc_mid = photo_hcost(or_mid)
for k in range(N_mid): hc_mid[k, k] = hc_mid[k, k+N_mid] = hc_mid[k+N_mid, k] = hc_mid[k+N_mid, k+N_mid] = 1e15
mid_strips = build_strips_exact(N_mid, hc_mid, 3, 14)

mid_candidates = []
for s in mid_strips:
    imgs0 = [or_mid[idx] for idx in s]
    imgs1 = [im[::-1, ::-1] for im in reversed(imgs0)]
    mid_candidates.append((imgs0, imgs1))

l0 = [k for k, p in enumerate(row0_ph) if ((255 - p[110:475, 2:45].astype(int)).max(axis=2) <= 4).all()][0]
r0 = [k for k, p in enumerate(row0_ph) if ((255 - p[110:475, 50:94].astype(int)).max(axis=2) <= 4).all()][0]
hc0 = photo_hcost(np.array(row0_ph))
for k in range(14): hc0[k, k] = 1e15
row0_imgs = [row0_ph[k] for k in solve_k_exact(hc0, l0, r0)]

best_cost, best_seq = 1e18, None
for perm in itertools.permutations(range(3)):
    for flips in itertools.product([0, 1], repeat=3):
        seq = [row0_imgs] + [mid_candidates[perm[k]][flips[k]] for k in range(3)]
        c_tot = sum(np.trace(photo_vcost_up(seq[r], seq[r+1])) for r in range(3))
        if c_tot < best_cost:
            best_cost, best_seq = c_tot, seq

print(f"Photo 48-way best vertical trace cost: {best_cost:.2f} (avg {best_cost/42:.2f} per boundary!)")

# Now Row 4 matching against true Row 3 bottom!
vc34 = photo_vcost_up(best_seq[3], row4_ph) # (14_col, 14_piece)
arr4 = np.array(row4_ph, dtype=np.float32)
bg_w = np.array([255.0, 255.0, 255.0], dtype=np.float32)
def wf_white(d):
    return np.stack([d[..., 2] - 0.455 * d[..., 0], d[..., 1] - 0.733 * d[..., 0]], axis=-1)

r4_wf = wf_white(arr4[:, 20:140, 95, :] - bg_w)
l4_wf = wf_white(arr4[:, 20:140, 0, :] - bg_w)
r4_wf[np.abs(r4_wf) < 4.0] = 0.0; l4_wf[np.abs(l4_wf) < 4.0] = 0.0
r4_s = gaussian_filter1d(r4_wf, sigma=1.2, axis=1).reshape(14, -1)
l4_s = gaussian_filter1d(l4_wf, sigma=1.2, axis=1).reshape(14, -1)
hc4_text = ((r4_s**2).sum(1)[:,None] + (l4_s**2).sum(1)[None,:] - 4.0 * np.maximum(0, r4_s @ l4_s.T)) * 0.002
np.fill_diagonal(hc4_text, 1e15)

l4 = [k for k, p in enumerate(row4_ph) if ((255 - p[1:7, 2:45].astype(int)).max(axis=2) <= 4).all()][0]
r4 = [k for k, p in enumerate(row4_ph) if ((255 - p[1:7, 50:94].astype(int)).max(axis=2) <= 4).all()][0]
ord4 = solve_k_exact(hc4_text, l4, r4, unary=vc34.T * 5.0)
print("Photo Row 4 vertical match costs now:", [round(float(vc34[c, ord4[c]]), 2) for c in range(14)])
best_seq.append([row4_ph[k] for k in ord4])

blank480_patch = w480[b4[0]]
blank312_patch = w312[b3[0]]
page3 = np.zeros((2232, 1728, 3), dtype=np.uint8)
for r in range(4):
    page3[r*480:(r+1)*480, :] = np.concatenate([blank480_patch, blank480_patch] + best_seq[r] + [blank480_patch, blank480_patch], axis=1)
page3[1920:2232, :] = np.concatenate([blank312_patch, blank312_patch] + best_seq[4] + [blank312_patch, blank312_patch], axis=1)
cv2.imwrite("page3.png", page3)
print("page3.png updated!")
