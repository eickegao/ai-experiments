import numpy as np
p = np.load('pieces.npz')['p320']
N = len(p)
# inner edges
L = p[:, :, 1, :].astype(np.float32)  # (N, 320, 3)
R = p[:, :, -2, :].astype(np.float32)
right_std = R.std(axis=(1, 2))
content = np.where(right_std > 12)[0]
rng = np.random.default_rng(0)
sample = rng.choice(content, size=60, replace=False)

def ssd_shift(r, L, shift):
    # compare r shifted relative to L
    if shift == 0:
        return ((L - r) ** 2).sum(axis=(1, 2))
    elif shift > 0:
        return ((L[:, shift:] - r[:, :-shift]) ** 2).sum(axis=(1, 2))
    else:
        s = -shift
        return ((L[:, :-s] - r[:, s:]) ** 2).sum(axis=(1, 2))

best_list = []
margin_list = []
shift_list = []
for idx in sample:
    r = R[idx]
    best_ssd = None
    best_sh = 0
    all_best = []
    for sh in range(-3, 4):
        ssd = ssd_shift(r, L, sh)
        ssd[idx] = 1e18
        all_best.append(ssd)
    stacked = np.stack(all_best, 0)  # (7, N)
    # best over shifts for each candidate, then best candidate
    min_over_shift = stacked.min(0)
    order = np.argsort(min_over_shift)[:3]
    b, s = min_over_shift[order[0]], min_over_shift[order[1]]
    best_list.append(b)
    margin_list.append(s / (b + 1))
    shift_list.append(int(np.argmin(stacked[:, order[0]]) - 3))

best_list = np.array(best_list)
margin_list = np.array(margin_list)
print('shift-tolerant best SSD pct', np.percentile(best_list, [10, 25, 50, 75, 90]).astype(int))
print('margin med', np.median(margin_list), '>1.5', (margin_list>1.5).mean(), '>2', (margin_list>2).mean(), '>3', (margin_list>3).mean())
print('best shifts', np.unique(shift_list, return_counts=True))

# How many have very low SSD (likely true)?
print('SSD<20000', (best_list<20000).mean(), 'SSD<50000', (best_list<50000).mean(), 'SSD<100000', (best_list<100000).mean())
