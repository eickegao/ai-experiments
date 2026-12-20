import numpy as np
p = np.load('pieces.npz')['p320']
N = len(p)
gray = p.astype(np.float32).mean(3)
dark = ((gray < 100).mean(axis=(1,2)))
# text-like: some dark but not mostly dark (not photo)
text = np.where((dark > 0.015) & (dark < 0.25))[0]
print('text-like pieces', len(text))

L = p[:, :, 1, :].astype(np.float32)
R = p[:, :, -2, :].astype(np.float32)
# just check a sample of text pieces' best match using same-orient and flip, shift 0 only, grayscale for speed? use color
Rf = R.reshape(N, -1)
Lf = L.reshape(N, -1)
Rrev = R[:, ::-1].reshape(N, -1)
Lrev = L[:, ::-1].reshape(N, -1)

# For 40 text pieces, best SSD and margin across 4 configs
rng = np.random.default_rng(0)
sample = rng.choice(text, 40, replace=False)
results = []
for i in sample:
    best_val, second = 1e18, 1e18
    for Af, Bf in ((Rf, Lf), (Rf, Rrev), (Lrev, Lf), (Lrev, Rrev)):
        ssd = ((Bf - Af[i])**2).sum(1)
        ssd[i] = 1e18
        order = np.argsort(ssd)[:2]
        if ssd[order[0]] < best_val:
            second = min(second, best_val)
            best_val = ssd[order[0]]
        else:
            second = min(second, ssd[order[0]])
        second = min(second, ssd[order[1]])
    results.append((best_val, second/(best_val+1)))
results = np.array(results)
print('text best SSD pct', np.percentile(results[:,0], [10,25,50,75,90]).astype(int))
print('text margin pct', np.percentile(results[:,1], [25,50,75]))
print('SSD<20k', (results[:,0]<20000).mean(), '<50k', (results[:,0]<50000).mean(), '<100k', (results[:,0]<100000).mean())
print('margin>1.3', (results[:,1]>1.3).mean(), '>1.5', (results[:,1]>1.5).mean())
