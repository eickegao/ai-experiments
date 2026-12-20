import numpy as np
p = np.load('pieces.npz')['p320']
N = len(p)
L = p[:, :, 1, :].astype(np.float32)  # (N, 320, 3)
R = p[:, :, -2, :].astype(np.float32)
right_std = R.std(axis=(1, 2))
content = np.where(right_std > 12)[0]
rng = np.random.default_rng(0)
sample = rng.choice(content, size=80, replace=False)

def ssd_shift(r, L, shift):
    if shift > 0:
        return ((L[:, shift:, :] - r[:-shift, :]) ** 2).sum(axis=(1, 2))
    elif shift < 0:
        s = -shift
        return ((L[:, :-s, :] - r[s:, :]) ** 2).sum(axis=(1, 2))
    else:
        return ((L - r) ** 2).sum(axis=(1, 2))

best_list, margin_list, shift_list = [], [], []
for idx in sample:
    r = R[idx]
    stacked = []
    for sh in range(-3, 4):
        ssd = ssd_shift(r, L, sh)
        ssd = ssd.copy()
        ssd[idx] = 1e18
        stacked.append(ssd)
    stacked = np.stack(stacked, 0)
    min_over_shift = stacked.min(0)
    order = np.argsort(min_over_shift)[:2]
    b, s = min_over_shift[order[0]], min_over_shift[order[1]]
    best_list.append(b)
    margin_list.append(s / (b + 1))
    shift_list.append(int(np.argmin(stacked[:, order[0]]) - 3))

best_list = np.array(best_list)
margin_list = np.array(margin_list)
print('best SSD pct', np.percentile(best_list, [10, 25, 50, 75, 90]).astype(int))
print('margin med', round(float(np.median(margin_list)), 2),
      '>1.5', round(float((margin_list>1.5).mean()), 2),
      '>2', round(float((margin_list>2).mean()), 2),
      '>3', round(float((margin_list>3).mean()), 2))
print('shifts', dict(zip(*[a.tolist() for a in np.unique(shift_list, return_counts=True)])))
print('SSD<15000', round(float((best_list<15000).mean()), 2),
      'SSD<40000', round(float((best_list<40000).mean()), 2),
      'SSD<100000', round(float((best_list<100000).mean()), 2))
