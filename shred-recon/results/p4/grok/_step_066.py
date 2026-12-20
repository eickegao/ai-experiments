import numpy as np
p = np.load('pieces.npz')['p320']
N = len(p)
# use inner clean columns
left = p[:, :, 1, :].astype(np.float32).reshape(N, -1)
right = p[:, :, -2, :].astype(np.float32).reshape(N, -1)
# also try col 2 and -3
left_b = p[:, :, 2, :].astype(np.float32).reshape(N, -1)
right_b = p[:, :, -3, :].astype(np.float32).reshape(N, -1)

left_std = p[:, :, 1, :].std(axis=(1, 2))
right_std = p[:, :, -2, :].std(axis=(1, 2))
content = np.where(right_std > 12)[0]
print('content', len(content))

rng = np.random.default_rng(0)
sample = rng.choice(content, size=100, replace=False)

def eval_match(R, L, sample, name):
    best, second, margins = [], [], []
    for idx in sample:
        r = R[idx]
        ssd = ((L - r) ** 2).sum(1)
        ssd[idx] = 1e18
        order = np.argsort(ssd)[:2]
        b, s = ssd[order[0]], ssd[order[1]]
        best.append(b); second.append(s); margins.append(s / (b + 1))
    best, second, margins = map(np.array, (best, second, margins))
    print(f'{name}: best median {np.median(best):.0f}  2nd median {np.median(second):.0f}  '
          f'margin med {np.median(margins):.2f}  >1.5 {(margins>1.5).mean():.2f}  >2 {(margins>2).mean():.2f}  >3 {(margins>3).mean():.2f}')
    print(f'   best SSD pct {np.percentile(best, [10,25,50,75,90]).astype(int)}')

eval_match(right, left, sample, 'col1 vs col-2')
eval_match(right_b, left_b, sample, 'col2 vs col-3')

# also try matching right col -2 against left col 1 AND left col 2 (maybe 1px offset between pieces)
# and the average of a few columns as a thicker edge descriptor
# thicker: columns 1-3 vs -4:-1
thick_r = p[:, :, -4:-1, :].astype(np.float32).reshape(N, -1)
thick_l = p[:, :, 1:4, :].astype(np.float32).reshape(N, -1)
eval_match(thick_r, thick_l, sample, 'thick 3col')

# normalized correlation instead of SSD
def eval_corr(R, L, sample, name):
    Rn = R - R.mean(1, keepdims=True)
    Ln = L - L.mean(1, keepdims=True)
    Rn = Rn / (np.linalg.norm(Rn, axis=1, keepdims=True) + 1e-6)
    Ln = Ln / (np.linalg.norm(Ln, axis=1, keepdims=True) + 1e-6)
    best, second = [], []
    for idx in sample:
        corr = Ln @ Rn[idx]
        corr[idx] = -1
        order = np.argsort(corr)[::-1][:2]
        best.append(corr[order[0]]); second.append(corr[order[1]])
    best, second = np.array(best), np.array(second)
    print(f'{name}: best corr med {np.median(best):.3f}  2nd {np.median(second):.3f}  '
          f'gap med {np.median(best-second):.3f}  best>0.8 {(best>0.8).mean():.2f} >0.9 {(best>0.9).mean():.2f}')

eval_corr(right, left, sample, 'corr col1/-2')
eval_corr(thick_r, thick_l, sample, 'corr thick')
