import numpy as np
p = np.load('pieces.npz')['p320']
N = len(p)
# ink profile: min gray across width (inner cols), per row
gray = p[:, :, 2:30, :].astype(np.float32).mean(3)  # (N, 320, 28)
ink = gray.min(axis=2)  # (N, 320) darkest pixel per row
# also mean darkness
dark = (gray < 180).mean(axis=2)  # (N, 320)

# content richness
rich = dark.mean(1)
print('rich percentiles', np.percentile(rich, [10, 25, 50, 75, 90]))
content = np.where(rich > 0.02)[0]
print('content pieces', len(content))

# For a sample piece, find best profile correlation
rng = np.random.default_rng(0)
sample = rng.choice(content, size=40, replace=False)

# normalize profiles
def norm(x):
    x = x - x.mean(1, keepdims=True)
    return x / (np.linalg.norm(x, axis=1, keepdims=True) + 1e-6)

Dn = norm(dark)
In = norm(ink)

best_corrs = []
margins = []
for idx in sample:
    c = Dn @ Dn[idx]
    c[idx] = -1
    order = np.argsort(c)[::-1]
    best_corrs.append(c[order[0]])
    margins.append(c[order[0]] - c[order[1]])
best_corrs = np.array(best_corrs)
margins = np.array(margins)
print('profile best corr pct', np.percentile(best_corrs, [10, 25, 50, 75, 90]))
print('gap pct', np.percentile(margins, [25, 50, 75]))
print('best>0.9', (best_corrs>0.9).mean(), '>0.8', (best_corrs>0.8).mean(), '>0.7', (best_corrs>0.7).mean())

# How many pieces have high correlation with a given piece? (same row should be ~53 others)
idx = sample[0]
c = Dn @ Dn[idx]
c[idx] = -1
print('sample0: n with corr>0.8', (c>0.8).sum(), '>0.6', (c>0.6).sum(), '>0.4', (c>0.4).sum(), '>0.3', (c>0.3).sum())
print('top 10 corrs', np.sort(c)[-10:][::-1])
