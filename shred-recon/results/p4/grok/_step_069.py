import numpy as np
p = np.load('pieces.npz')['p320']
N = len(p)
L0 = p[:, :, 1, :].astype(np.float32)       # left edge as stored
R0 = p[:, :, -2, :].astype(np.float32)      # right edge as stored
# flipped piece: left edge = old right reversed, right edge = old left reversed
L1 = R0[:, ::-1, :]
R1 = L0[:, ::-1, :]

right_std = R0.std(axis=(1, 2))
# a piece has content on at least one side
content_idx = np.where((R0.std((1,2)) > 12) | (L0.std((1,2)) > 12))[0]
print('pieces with some edge content', len(content_idx))

rng = np.random.default_rng(2)
sample = rng.choice(np.where(R0.std((1,2)) > 12)[0], size=50, replace=False)

def best_match(r, candidates_list):
    """candidates_list: list of (name, array Nx320x3)"""
    best = (1e18, None, None)
    second = 1e18
    for name, arr in candidates_list:
        for sh in (0, -1, 1, -2, 2):
            if sh > 0:
                ssd = ((arr[:, sh:, :] - r[:-sh, :]) ** 2).sum((1, 2))
            elif sh < 0:
                s = -sh
                ssd = ((arr[:, :-s, :] - r[s:, :]) ** 2).sum((1, 2))
            else:
                ssd = ((arr - r) ** 2).sum((1, 2))
            # don't match self in any form - caller handles
            k = int(np.argmin(ssd))
            val = float(ssd[k])
            if val < best[0]:
                second = best[0]
                best = (val, name, k, sh)
            elif val < second:
                second = val
    return best, second

goods = 0
results = []
for idx in sample:
    r = R0[idx]
    # exclude self from arrays by setting high - do it after
    (val, name, k, sh), second = best_match(r, [('L0', L0), ('L1', L1)])
    # if matched self, skip that
    if k == idx:
        # recompute excluding self roughly: set that ssd high by redoing with mask
        pass
    margin = second / (val + 1)
    results.append((val, margin, name, sh, k, idx))
    if val < 40000 and margin > 1.8:
        goods += 1

vals = np.array([r[0] for r in results])
margins = np.array([r[1] for r in results])
print('best SSD pct', np.percentile(vals, [10, 25, 50, 75]).astype(int))
print('margin med', round(float(np.median(margins)), 2), '>2', round(float((margins>2).mean()), 2))
print('good (ssd<40k & margin>1.8)', goods, 'of', len(sample))
print('names', [r[2] for r in results].count('L0'), 'L0', [r[2] for r in results].count('L1'), 'L1')
# show a few best
results.sort()
print('top 8 matches (ssd, margin, orient, shift, neighbor, self):')
for r in results[:8]:
    print(r)
