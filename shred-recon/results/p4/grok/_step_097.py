import numpy as np
p = np.load('pieces.npz')['p320']
N = len(p)
gray = p.astype(np.float32).mean(3)  # (N, 320, 32)
# ink near left edge (cols 1-5) and right edge (cols -6:-1)
ink_l = (gray[:, :, 1:6] < 140).any(2)  # (N, 320) bool
ink_r = (gray[:, :, -6:-1] < 140).any(2)
# also density
den_l = (gray[:, :, 1:6] < 140).mean(2)
den_r = (gray[:, :, -6:-1] < 140).mean(2)

dark = (gray < 100).mean((1,2))
text = np.where((dark > 0.01) & (dark < 0.3))[0]
print('text', len(text))

# correlation of density profiles
def norm(x):
    x = x - x.mean(1, keepdims=True)
    n = np.linalg.norm(x, axis=1, keepdims=True) + 1e-6
    return x / n

# only among text pieces for speed? compare all
Dl = den_l.astype(np.float32)
Dr = den_r.astype(np.float32)
rng = np.random.default_rng(1)
sample = rng.choice(text, 40, replace=False)
bests, margins = [], []
for i in sample:
    # same orient: right of i vs left of others
    c = Dl @ (Dr[i] - Dr[i].mean()) 
    # better correlation
    r = Dr[i]
    r = r - r.mean()
    r = r / (np.linalg.norm(r)+1e-6)
    ln = Dl - Dl.mean(1, keepdims=True)
    ln = ln / (np.linalg.norm(ln, axis=1, keepdims=True)+1e-6)
    corr = ln @ r
    corr[i] = -1
    # flip: left of flipped = right reversed
    r2 = Dr[i, ::-1]
    r2 = r2 - r2.mean()
    r2 = r2 / (np.linalg.norm(r2)+1e-6)
    # flipped partner's left edge = their right edge reversed, so compare r (our right) with Dr reversed? 
    # If partner is flipped, their left edge content = their original right edge reversed = Dr[partner, ::-1]
    # We compare our right Dr[i] with Dr[j, ::-1]
    Drn = Dr[:, ::-1]
    Drn = Drn - Drn.mean(1, keepdims=True)
    Drn = Drn / (np.linalg.norm(Drn, axis=1, keepdims=True)+1e-6)
    corr2 = Drn @ r
    corr2[i] = -1
    allc = np.maximum(corr, corr2)
    order = np.argsort(allc)[::-1]
    bests.append(allc[order[0]])
    margins.append(allc[order[0]] - allc[order[1]])
bests = np.array(bests)
margins = np.array(margins)
print('ink-profile best corr pct', np.percentile(bests, [10,25,50,75,90]))
print('gap pct', np.percentile(margins, [25,50,75]))
print('corr>0.8', (bests>0.8).mean(), '>0.6', (bests>0.6).mean(), '>0.5', (bests>0.5).mean())
