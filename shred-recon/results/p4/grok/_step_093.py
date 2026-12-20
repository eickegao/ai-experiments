import numpy as np
import cv2
p = np.load('pieces.npz')['p320']
N = len(p)
# blur each piece slightly
blurred = np.stack([cv2.GaussianBlur(p[i], (3, 3), 0.8) for i in range(N)])
gray = p.astype(np.float32).mean(3)
dark = (gray < 100).mean((1,2))
text = np.where((dark > 0.015) & (dark < 0.25))[0]
L = blurred[:, :, 1:4, :].astype(np.float32).mean(2)  # avg of 3 cols, (N, 320, 3)
R = blurred[:, :, -4:-1, :].astype(np.float32).mean(2)
rng = np.random.default_rng(0)
sample = rng.choice(text, 30, replace=False)
Rf = R.reshape(N, -1)
Lf = L.reshape(N, -1)
bests, margins = [], []
for i in sample:
    ssd = ((Lf - Rf[i])**2).sum(1)
    ssd[i] = 1e18
    # also flip
    Rrev = R[:, ::-1].reshape(N, -1)
    ssd2 = ((Rrev - Rf[i])**2).sum(1)
    ssd2[i] = 1e18
    allv = np.minimum(ssd, ssd2)
    order = np.argsort(allv)[:2]
    bests.append(allv[order[0]])
    margins.append(allv[order[1]]/(allv[order[0]]+1))
bests = np.array(bests)
margins = np.array(margins)
print('blurred text SSD pct', np.percentile(bests, [10,25,50,75]).astype(int))
print('margin med', round(float(np.median(margins)),2), '>1.5', round(float((margins>1.5).mean()),2))
print('SSD<20k', round(float((bests<20000).mean()),2), '<50k', round(float((bests<50000).mean()),2))
