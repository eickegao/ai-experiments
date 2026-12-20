import numpy as np
p = np.load('pieces.npz')['p320']
N = len(p)
gray = p.astype(np.float32).mean(3)
# full-width ink profile (not just edge) - where text lines are
ink = (gray < 160).mean(2).astype(np.float32)  # (N, 320)
# normalize
ink_n = ink - ink.mean(1, keepdims=True)
ink_n = ink_n / (np.linalg.norm(ink_n, axis=1, keepdims=True) + 1e-6)

# content pieces only
rich = ink.mean(1)
content = np.where(rich > 0.01)[0]
print('content', len(content))

# cluster via greedy: pick seeds, assign pieces with corr > 0.5
# Use a simple approach: compute corr matrix for content (750 x 750 is fine)
C = content
M = ink_n[C] @ ink_n[C].T  # (n, n)
print('corr matrix', M.shape, 'median', np.median(M))

# For each piece, count how many have corr > 0.55 (potential row-mates, expect ~20-50)
high = (M > 0.55).sum(1)
print('row-mates >0.55 pct', np.percentile(high, [10,25,50,75,90]))
print('>0.7 count pct', np.percentile((M>0.7).sum(1), [25,50,75]))

# Within high-corr neighbors, does edge SSD identify a unique best?
L = p[:, :, 1, :].astype(np.float32).reshape(N, -1)
R = p[:, :, -2, :].astype(np.float32).reshape(N, -1)
rng = np.random.default_rng(0)
sample_local = rng.choice(len(C), 30, replace=False)
margins = []
best_ssds = []
n_cands = []
for li in sample_local:
    i = C[li]
    mates = np.where(M[li] > 0.5)[0]
    mates = mates[mates != li]
    n_cands.append(len(mates))
    if len(mates) < 2:
        continue
    mate_ids = C[mates]
    ssd = ((L[mate_ids] - R[i])**2).sum(1)
    order = np.argsort(ssd)
    best_ssds.append(ssd[order[0]])
    margins.append(ssd[order[1]] / (ssd[order[0]]+1))
margins = np.array(margins)
best_ssds = np.array(best_ssds)
print('within-row cands median', np.median(n_cands))
print('within-row best SSD pct', np.percentile(best_ssds, [25,50,75]).astype(int))
print('within-row margin med', np.median(margins), '>1.5', (margins>1.5).mean(), '>2', (margins>2).mean())
