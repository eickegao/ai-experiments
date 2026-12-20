import numpy as np
p = np.load('pieces.npz')['p320']
N = len(p)
gray = p.astype(np.float32).mean(3)
dark = (gray < 100).mean((1,2))
text = np.where((dark > 0.015) & (dark < 0.25))[0]
L = p[:, :, 1, :].astype(np.float32)
R = p[:, :, -2, :].astype(np.float32)
rng = np.random.default_rng(0)
sample = rng.choice(text, 30, replace=False)

def ssd_at(r, arr, sh):
    if sh > 0:
        return ((arr[:, sh:] - r[:-sh])**2).sum((1,2))
    elif sh < 0:
        s = -sh
        return ((arr[:, :-s] - r[s:])**2).sum((1,2))
    return ((arr - r)**2).sum((1,2))

bests = []
best_shifts = []
margins = []
for i in sample:
    r = R[i]
    best_val, second, bsh = 1e18, 1e18, 0
    for arr in (L, R[:, ::-1]):
        for sh in range(-6, 7):
            ssd = ssd_at(r, arr, sh)
            ssd[i] = 1e18
            k = int(np.argmin(ssd))
            val = float(ssd[k])
            # second
            ssd[k] = 1e18
            val2 = float(ssd.min())
            if val < best_val:
                second = min(second, best_val, val2)
                best_val = val
                bsh = sh
            else:
                second = min(second, val)
    bests.append(best_val)
    best_shifts.append(bsh)
    margins.append(second/(best_val+1))
bests = np.array(bests)
margins = np.array(margins)
print('with shift±6: SSD pct', np.percentile(bests, [10,25,50,75]).astype(int))
print('margin med', np.median(margins), '>1.5', (margins>1.5).mean())
print('SSD<30k', (bests<30000).mean(), '<80k', (bests<80000).mean())
print('shifts', dict(zip(*[a.tolist() for a in np.unique(best_shifts, return_counts=True)])))
