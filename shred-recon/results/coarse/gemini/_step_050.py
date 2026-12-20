import numpy as np
import cv2
import itertools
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

d4, i4, ph4, b4 = [], [], [], []
for idx, p in enumerate(w480):
    sub = p[2:-2, 2:-2].astype(int)
    nw = (255 - sub).max(axis=2) > 4
    if nw.sum() == 0:
        b4.append(idx); continue
    pix = sub[nw]
    d_m = (np.abs(pix[:, None, :] - doodle_colors[None, :, :]).max(axis=2) <= 2).any(axis=1).sum()
    i_m = (np.abs(pix[:, None, :] - invoice_exact[None, :, :]).max(axis=2) <= 2).any(axis=1).sum()
    gray_frac = ((np.abs(pix[:,0] - pix[:,1]) <= 3) & (np.abs(pix[:,1] - pix[:,2]) <= 3)).mean()
    if d_m >= 15 or idx in (206, 0): # idx 0 is the black box border piece of Doodle!
        d4.append(idx)
    elif i_m >= 15 or idx in (129, 65, 112):
        i4.append(idx)
    elif gray_frac < 0.75 or idx == 31:
        ph4.append(idx)
    else:
        i4.append(idx)

d3 = [idx for idx in range(len(w312)) if ((np.abs(w312[idx, 2:-2, 2:-2].astype(int)[:, :, None, :] - doodle_colors[None, None, :, :]).max(axis=3) <= 2).any(axis=2).sum() >= 15)]
i3 = [idx for idx in range(len(w312)) if ((np.abs(w312[idx, 2:-2, 2:-2].astype(int) - np.array([121, 78, 31])).max(axis=2) <= 2).sum() >= 15)]
b3 = [idx for idx in range(len(w312)) if ((255 - w312[idx, 2:-2, 2:-2].astype(int)).max(axis=2) > 4).sum() == 0]

print(f"Exact pool sizes -> d4={len(d4)} (expected 72!), d3={len(d3)} (expected 18!), i4={len(i4)} (expected 66!), i3={len(i3)} (expected 16!)")

# ==========================================================
# RE-SOLVE PAGE 4 (CHILD'S DOODLE) WITH ALL 72 TRUE PIECES (INCLUDING w480[0]!)
# ==========================================================
bg_w = np.array([255.0, 255.0, 255.0], dtype=np.float32)
def wf_white(d):
    return np.stack([d[..., 2] - 0.455 * d[..., 0], d[..., 1] - 0.733 * d[..., 0]], axis=-1)

def compute_white_hcost(patches):
    N = len(patches)
    oriented = np.concatenate([patches, patches[:, ::-1, ::-1, :]], axis=0).astype(np.float32)
    M = 2 * N
    r0 = wf_white(oriented[:, 1:-1, 95, :] - bg_w)
    l0 = wf_white(oriented[:, 1:-1, 0, :] - bg_w)
    r0[np.abs(r0) < 4.0] = 0.0; l0[np.abs(l0) < 4.0] = 0.0
    r1 = oriented[:, 1:-1, 94, :] - bg_w
    l1 = oriented[:, 1:-1, 1, :] - bg_w
    r1[np.abs(r1) < 3.0] = 0.0; l1[np.abs(l1) < 3.0] = 0.0

    r0_s1 = gaussian_filter1d(r0, sigma=0.9, axis=1).reshape(M, -1)
    l0_s1 = gaussian_filter1d(l0, sigma=0.9, axis=1).reshape(M, -1)
    r0_s2 = gaussian_filter1d(r0, sigma=2.2, axis=1).reshape(M, -1)
    l0_s2 = gaussian_filter1d(l0, sigma=2.2, axis=1).reshape(M, -1)
    r1_s1 = gaussian_filter1d(r1, sigma=1.0, axis=1).reshape(M, -1)
    l1_s1 = gaussian_filter1d(l1, sigma=1.0, axis=1).reshape(M, -1)
    r1_s2 = gaussian_filter1d(r1, sigma=2.5, axis=1).reshape(M, -1)
    l1_s2 = gaussian_filter1d(l1, sigma=2.5, axis=1).reshape(M, -1)

    r_line = ((255.0 - oriented[:, 1:-1, 77:95, :]).max(axis=-1) > 15).mean(axis=-1).astype(np.float32)
    l_line = ((255.0 - oriented[:, 1:-1, 1:19, :]).max(axis=-1) > 15).mean(axis=-1).astype(np.float32)
    r_ls = gaussian_filter1d(r_line, sigma=6.0, axis=1)
    l_ls = gaussian_filter1d(l_line, sigma=6.0, axis=1)

    def pair_cost(A, B, reward=3.8):
        nA = (A**2).sum(axis=1)[:, None]
        nB = (B**2).sum(axis=1)[None, :]
        dot = A @ B.T
        return nA + nB - reward * np.maximum(0, dot) + 1.5 * np.minimum(0, -dot)

    cost = (2.2 * pair_cost(r0_s1, l0_s1, 4.0) +
            1.2 * pair_cost(r0_s2, l0_s2, 4.0) +
            1.5 * pair_cost(r1_s1, l1_s1, 3.8) +
            0.8 * pair_cost(r1_s2, l1_s2, 3.8) +
            4000.0 * pair_cost(r_ls, l_ls, 3.0))
    for i in range(N):
        cost[i, i] = cost[i, i+N] = cost[i+N, i] = cost[i+N, i+N] = 1e15
    return oriented.astype(np.uint8), cost

def strip_vcost(top_row_img, bot_row_img):
    b0 = wf_white(top_row_img[-1, :, :].astype(np.float32) - bg_w)
    t0 = wf_white(bot_row_img[0, :, :].astype(np.float32) - bg_w)
    b0[np.abs(b0) < 4.0] = 0.0; t0[np.abs(t0) < 4.0] = 0.0
    b1 = top_row_img[-2, :, :].astype(np.float32) - bg_w
    t1 = bot_row_img[1, :, :].astype(np.float32) - bg_w
    b1[np.abs(b1) < 3.0] = 0.0; t1[np.abs(t1) < 3.0] = 0.0
    b0_s = gaussian_filter1d(b0, sigma=1.5, axis=0).ravel()
    t0_s = gaussian_filter1d(t0, sigma=1.5, axis=0).ravel()
    b1_s = gaussian_filter1d(b1, sigma=2.0, axis=0).ravel()
    t1_s = gaussian_filter1d(t1, sigma=2.0, axis=0).ravel()
    def sc(a, b, rew=4.0):
        d = float(np.dot(a, b))
        return float(np.dot(a, a) + np.dot(b, b)) - (rew * d if d >= 0 else -1.5 * d)
    return 2.0 * sc(b0_s, t0_s, 4.0) + 1.5 * sc(b1_s, t1_s, 3.8)

def build_strips_exact(N, hcost, num_rows, width=18):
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

doo480 = w480[d4]
doo312 = w312[d3]
or480_d, hc480_d = compute_white_hcost(doo480)
or312_d, hc312_d = compute_white_hcost(doo312)
strips4_d = build_strips_exact(72, hc480_d, 4, 18)
strips1_d = build_strips_exact(18, hc312_d, 1, 18)
s4_imgs = [(np.concatenate([or480_d[idx] for idx in s], axis=1), np.concatenate([or480_d[idx] for idx in s], axis=1)[::-1, ::-1]) for s in strips4_d]
im312_0 = np.concatenate([or312_d[idx] for idx in strips1_d[0]], axis=1)
s1_imgs = (im312_0, im312_0[::-1, ::-1])

vc_44 = np.zeros((4, 2, 4, 2))
for i in range(4):
    for fi in range(2):
        for j in range(4):
            if i == j: continue
            for fj in range(2): vc_44[i, fi, j, fj] = strip_vcost(s4_imgs[i][fi], s4_imgs[j][fj])
vc_41 = np.zeros((4, 2, 2))
for i in range(4):
    for fi in range(2):
        for fj in range(2): vc_41[i, fi, fj] = strip_vcost(s4_imgs[i][fi], s1_imgs[fj])

best_c, best_cfg = 1e18, None
for perm in itertools.permutations(range(4)):
    for flips in itertools.product([0, 1], repeat=4):
        for f4 in [0, 1]:
            c = (vc_44[perm[0], flips[0], perm[1], flips[1]] +
                 vc_44[perm[1], flips[1], perm[2], flips[2]] +
                 vc_44[perm[2], flips[2], perm[3], flips[3]] +
                 vc_41[perm[3], flips[3], f4])
            if c < best_c: best_c, best_cfg = c, (perm, flips, f4)

perm, flips, f4 = best_cfg
page4 = np.zeros((2232, 1728, 3), dtype=np.uint8)
for r in range(4): page4[r*480:(r+1)*480, :] = s4_imgs[perm[r]][flips[r]]
page4[1920:2232, :] = s1_imgs[f4]
cv2.imwrite("page4.png", page4)
print("Updated page4.png! Cost:", best_c)
