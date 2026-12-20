import numpy as np
from PIL import Image
import time
t0 = time.time()
data = np.load('pieces.npz')
p320 = data['p320']  # (1172, 320, 32, 3)
print(p320.shape, p320.dtype)

# edge profiles: outer column, float
# also try mean of outer 2 columns
N = p320.shape[0]
left = p320[:, :, 0, :].astype(np.float32)   # (N, 320, 3)
right = p320[:, :, -1, :].astype(np.float32)
left2 = p320[:, :, 1, :].astype(np.float32)
right2 = p320[:, :, -2, :].astype(np.float32)

# variance of edges to detect blanks
left_std = left.std(axis=(1, 2))
right_std = right.std(axis=(1, 2))
print('left std percentiles', np.percentile(left_std, [10, 25, 50, 75, 90]))
print('right std percentiles', np.percentile(right_std, [10, 25, 50, 75, 90]))
print('left std < 5', (left_std < 5).mean(), '< 10', (left_std < 10).mean(), '< 15', (left_std < 15).mean())

# For a sample of content pieces, compute best SSD to other pieces
# Use flattened edges
def flat(e):
    return e.reshape(e.shape[0], -1)

Lf = flat(left)
Rf = flat(right)
# also flipped: flip means reverse along length
Lf_flip = flat(left[:, ::-1, :])
Rf_flip = flat(right[:, ::-1, :])

# To test match quality, pick 200 pieces with content on the right edge
content = np.where(right_std > 15)[0]
print('content right edges', len(content))
# compute SSD to all left edges (same orientation) for a subset
rng = np.random.default_rng(0)
sample = rng.choice(content, size=min(80, len(content)), replace=False)

# batch: for each sample right edge, SSD to all left edges
# SSD = ||R - L||^2 = ||R||^2 + ||L||^2 - 2 R·L
Lfn = Lf  # (N, D)
D = Lfn.shape[1]
print('D', D)

best_ssds = []
second_ssds = []
margins = []
for idx in sample:
    r = Rf[idx]  # (D,)
    # same orientation: r matches someone's left
    diff = Lfn - r
    ssd = (diff * diff).sum(1)
    ssd[idx] = 1e18  # not self, though left!=right usually
    order = np.argsort(ssd)
    best_ssds.append(ssd[order[0]])
    second_ssds.append(ssd[order[1]])
    margins.append(ssd[order[1]] / (ssd[order[0]] + 1e-6))

best_ssds = np.array(best_ssds)
second_ssds = np.array(second_ssds)
margins = np.array(margins)
print('best SSD percentiles', np.percentile(best_ssds, [10, 25, 50, 75, 90]))
print('second SSD percentiles', np.percentile(second_ssds, [10, 25, 50, 75, 90]))
print('margin (2nd/1st) percentiles', np.percentile(margins, [10, 25, 50, 75, 90]))
print('margin > 1.5', (margins > 1.5).mean(), '> 2', (margins > 2).mean(), '> 3', (margins > 3).mean())
print('t', time.time()-t0)

# also check flipped orientation best
best_flip = []
for idx in sample[:40]:
    r = Rf[idx][::-1]  # if the OTHER piece is flipped, its left edge reversed equals our right? 
    # Let's think carefully later. For now compare r reversed against left edges (meaning neighbor is flipped relative)
    diff = Lfn - r
    ssd = (diff * diff).sum(1)
    best_flip.append(ssd.min())
print('flipped-compare best SSD median', np.median(best_flip), 'vs same-orient', np.median(best_ssds[:40]))
