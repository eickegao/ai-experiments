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

def compute_horiz_cost(patches, bg_val):
    N = len(patches)
    oriented = np.concatenate([patches, patches[:, ::-1, ::-1, :]], axis=0)
    r1 = oriented[:, 1:-1, 94, :].astype(np.float32) - bg_val
    r2 = oriented[:, 1:-1, 93, :].astype(np.float32) - bg_val
    l1 = oriented[:, 1:-1, 1, :].astype(np.float32) - bg_val
    l2 = oriented[:, 1:-1, 2, :].astype(np.float32) - bg_val

    r_s1 = gaussian_filter1d(r1, sigma=1.2, axis=1).reshape(2*N, -1)
    l_s1 = gaussian_filter1d(l1, sigma=1.2, axis=1).reshape(2*N, -1)
    r_s2 = gaussian_filter1d(0.7*r1 + 0.3*r2, sigma=2.5, axis=1).reshape(2*N, -1)
    l_s2 = gaussian_filter1d(0.7*l1 + 0.3*l2, sigma=2.5, axis=1).reshape(2*N, -1)

    r_wide = np.linalg.norm(oriented[:, 1:-1, 86:95, :].astype(np.float32) - bg_val, axis=-1).mean(axis=-1)
    l_wide = np.linalg.norm(oriented[:, 1:-1, 1:10, :].astype(np.float32) - bg_val, axis=-1).mean(axis=-1)
    r_wide = gaussian_filter1d(r_wide, sigma=4.5, axis=1)
    l_wide = gaussian_filter1d(l_wide, sigma=4.5, axis=1)

    def pair_cost(A, B, reward=3.2):
        nA = (A**2).sum(axis=1)[:, None]
        nB = (B**2).sum(axis=1)[None, :]
        dot = A @ B.T
        return nA + nB - reward * np.maximum(0, dot) + 1.0 * np.minimum(0, -dot)

    cost = pair_cost(r_s1, l_s1, 3.3) + 0.8 * pair_cost(r_s2, l_s2, 3.3) + 0.5 * pair_cost(r_wide, l_wide, 2.8)
    for i in range(N):
        cost[i, i] = cost[i, i+N] = cost[i+N, i] = cost[i+N, i+N] = 1e15
    return oriented, cost

def compute_vert_cost(or_top, or_bot, bg_val, same_pool=False):
    # or_top: (2*Nt, Ht, 96, 3), or_bot: (2*Nb, Hb, 96, 3)
    # Match bottom of or_top (rows -2, -3) with top of or_bot (rows 1, 2)
    Mt = len(or_top)
    Mb = len(or_bot)
    b1 = or_top[:, -2, 1:-1, :].astype(np.float32) - bg_val
    b2 = or_top[:, -3, 1:-1, :].astype(np.float32) - bg_val
    t1 = or_bot[:, 1, 1:-1, :].astype(np.float32) - bg_val
    t2 = or_bot[:, 2, 1:-1, :].astype(np.float32) - bg_val

    b_s1 = gaussian_filter1d(b1, sigma=1.2, axis=1).reshape(Mt, -1)
    t_s1 = gaussian_filter1d(t1, sigma=1.2, axis=1).reshape(Mb, -1)
    b_s2 = gaussian_filter1d(0.7*b1 + 0.3*b2, sigma=2.5, axis=1).reshape(Mt, -1)
    t_s2 = gaussian_filter1d(0.7*t1 + 0.3*t2, sigma=2.5, axis=1).reshape(Mb, -1)

    def pair_cost(A, B, reward=3.3):
        nA = (A**2).sum(axis=1)[:, None]
        nB = (B**2).sum(axis=1)[None, :]
        dot = A @ B.T
        return nA + nB - reward * np.maximum(0, dot) + 1.0 * np.minimum(0, -dot)

    cost = pair_cost(b_s1, t_s1, 3.3) + 0.8 * pair_cost(b_s2, t_s2, 3.3)
    if same_pool:
        N = Mt // 2
        for i in range(N):
            cost[i, i] = cost[i, i+N] = cost[i+N, i] = cost[i+N, i+N] = 1e15
    return cost

or480, hcost480 = compute_horiz_cost(c480, bg)
or312, hcost312 = compute_horiz_cost(c312, bg)

# Kruskal-style chain builder for N pieces into R rows of width 18!
def build_strips(N, hcost, num_rows, width=18):
    def flip_state(s):
        return s + N if s < N else s - N
    def flip_chain(ch):
        return [flip_state(s) for s in reversed(ch)]

    # Start with N chains of length 1 (using state 0..N-1)
    chains = [[i] for i in range(N)]
    # Helper to find which chain and whether state s is at left or right end!
    # Notice: if chain is C = [s_0, ..., s_{k-1}], its flipped version is flip_chain(C) = [flip(s_{k-1}), ..., flip(s_0)].
    # An edge u -> v can merge chain A (if u is right end of A, or flip(A) has u as right end -> i.e. flip(u) is left end of A!)
    # with chain B (if v is left end of B, or flip(v) is right end of B!).
    # Note: hcost[u, v] == hcost[flip(v), flip(u)] by 180-deg symmetry!

    # Collect all candidate edges (u, v) with cost < 0 first, sorted by cost (or margin!)
    # Even better: iterative greedy best-merge! At each step, among all valid end-to-end merges of current chains
    # where len(A) + len(B) <= width (and we don't exceed num_rows constraint, i.e., can still pack into num_rows bins of size width!),
    # pick the one with minimum cost (or best margin)!
    def can_pack(lengths, num_bins, bin_cap):
        # Simple check: sort descending, first-fit decreasing
        bins = [0] * num_bins
        for l in sorted(lengths, reverse=True):
            placed = False
            # place in tightest or emptiest? First-fit decreasing:
            for b in range(num_bins):
                if bins[b] + l <= bin_cap:
                    bins[b] += l
                    placed = True
                    break
            if not placed:
                return False
        return True

    while len(chains) > num_rows:
        best_val = 1e18
        best_merge = None
        lengths = [len(c) for c in chains]
        for i in range(len(chains)):
            for j in range(i + 1, len(chains)):
                if len(chains[i]) + len(chains[j]) > width:
                    continue
                # Check if remaining lengths + merged length can still pack into num_rows x width!
                new_lengths = [lengths[k] for k in range(len(chains)) if k != i and k != j] + [lengths[i] + lengths[j]]
                if not can_pack(new_lengths, num_rows, width):
                    continue
                # 4 ways to attach chains[i] and chains[j]:
                for ci in (chains[i], flip_chain(chains[i])):
                    for cj in (chains[j], flip_chain(chains[j])):
                        # ci -> cj
                        c1 = hcost[ci[-1], cj[0]]
                        if c1 < best_val:
                            best_val = c1
                            best_merge = (i, j, ci + cj)
                        # cj -> ci
                        c2 = hcost[cj[-1], ci[0]]
                        if c2 < best_val:
                            best_val = c2
                            best_merge = (i, j, cj + ci)
        if best_merge is None:
            break
        i, j, merged = best_merge
        chains = [chains[k] for k in range(len(chains)) if k != i and k != j] + [merged]
    return chains

strips480 = build_strips(72, hcost480, 4, 18)
strips312 = build_strips(18, hcost312, 1, 18)
print("strips480 lengths:", [len(s) for s in strips480])
print("strips312 lengths:", [len(s) for s in strips312])

# Save a quick preview of the 5 strips before vertical alignment to see how clean horizontal assembly already is!
canvas = np.zeros((2232, 1728, 3), dtype=np.uint8)
y = 0
for r, s in enumerate(strips480):
    row_img = np.concatenate([or480[idx] for idx in s], axis=1)
    canvas[y:y+480, :] = row_img
    y += 480
row_312 = np.concatenate([or312[idx] for idx in strips312[0]], axis=1)
canvas[1920:2232, :] = row_312
cv2.imwrite("cream_test_raw.png", canvas)
