import numpy as np
from PIL import Image
import time
t0 = time.time()

p320 = np.load('pieces.npz')['p320']
p312 = np.load('pieces.npz')['p312']
print('loaded', p320.shape, p312.shape, flush=True)

def edges(p):
    L = p[:, :, 1, :].astype(np.float32)    # (N, H, 3)
    R = p[:, :, -2, :].astype(np.float32)
    return L, R

def build_links(p, ssd_thresh=25000, margin_thresh=1.6):
    N, H, W, _ = p.shape
    L, R = edges(p)
    # precompute shifted flats
    configs = []  # list of (name, A_right_flat, B_left_flat) 
    # We'll compute for each A the best (B, orient_A, orient_B, ssd)
    # orient 0 = as stored, 1 = flipped
    # A's right edge depends on orient_A:
    #   orient 0: R
    #   orient 1: L[:, ::-1]
    # B's left edge depends on orient_B:
    #   orient 0: L
    #   orient 1: R[:, ::-1]
    A_edges = {
        0: R,
        1: L[:, ::-1, :],
    }
    B_edges = {
        0: L,
        1: R[:, ::-1, :],
    }
    # best ssd and partner for each (piece, orient) as a RIGHT-side seeker
    best_ssd = np.full((N, 2), 1e18)
    best_partner = np.full((N, 2), -1, np.int32)  # partner piece
    best_partner_orient = np.full((N, 2), -1, np.int32)
    second_ssd = np.full((N, 2), 1e18)

    for oa in (0, 1):
        for ob in (0, 1):
            for sh in (0, -1, 1):
                Ae = A_edges[oa]
                Be = B_edges[ob]
                if sh > 0:
                    Af = Ae[:, :-sh, :].reshape(N, -1)
                    Bf = Be[:, sh:, :].reshape(N, -1)
                elif sh < 0:
                    s = -sh
                    Af = Ae[:, s:, :].reshape(N, -1)
                    Bf = Be[:, :-s, :].reshape(N, -1)
                else:
                    Af = Ae.reshape(N, -1)
                    Bf = Be.reshape(N, -1)
                # SSD matrix (N, N): rows A, cols B
                aa = (Af * Af).sum(1)[:, None]
                bb = (Bf * Bf).sum(1)[None, :]
                ssd = aa + bb - 2 * (Af @ Bf.T)
                # exclude self
                np.fill_diagonal(ssd, 1e18)
                # best and second for each A
                # partial sort
                part = np.argpartition(ssd, 2, axis=1)[:, :2]
                for i in range(N):
                    cands = part[i]
                    vals = ssd[i, cands]
                    order = np.argsort(vals)
                    bval, bidx = float(vals[order[0]]), int(cands[order[0]])
                    sval = float(vals[order[1]])
                    if bval < best_ssd[i, oa]:
                        # demote current best to second if better than second
                        if best_ssd[i, oa] < second_ssd[i, oa]:
                            second_ssd[i, oa] = best_ssd[i, oa]
                        best_ssd[i, oa] = bval
                        best_partner[i, oa] = bidx
                        best_partner_orient[i, oa] = ob
                    elif bval < second_ssd[i, oa]:
                        second_ssd[i, oa] = bval
                    if sval < second_ssd[i, oa] and cands[order[1]] != best_partner[i, oa]:
                        second_ssd[i, oa] = min(second_ssd[i, oa], sval)
    print(f'  link search done t={time.time()-t0:.1f}', flush=True)
    # confident links: low ssd, good margin, and mutual
    links = []  # (a, oa, b, ob, ssd)
    for i in range(N):
        for oa in (0, 1):
            b = best_partner[i, oa]
            if b < 0:
                continue
            ob = best_partner_orient[i, oa]
            ssd = best_ssd[i, oa]
            sec = second_ssd[i, oa]
            if ssd > ssd_thresh:
                continue
            if sec / (ssd + 1) < margin_thresh:
                continue
            # mutual: B's best LEFT-ward match should be A
            # We stored right-seekers. B with orient ob seeks rightward, not leftward.
            # Check the reverse: someone whose right matches... 
            # Simpler mutual: look at whether B in orient ob has i as its best when we consider the reverse direction.
            # I'll check reverse separately below.
            links.append((i, oa, int(b), int(ob), float(ssd)))
    print(f'  candidate links {len(links)}', flush=True)
    return links, best_ssd, best_partner, best_partner_orient, second_ssd

links320, *rest = build_links(p320, ssd_thresh=30000, margin_thresh=1.5)
print('links320', len(links320))
# show ssd distribution of links
if links320:
    ssds = np.array([l[4] for l in links320])
    print('link ssd pct', np.percentile(ssds, [10, 25, 50, 75, 90]).astype(int))
print('t', time.time()-t0)
