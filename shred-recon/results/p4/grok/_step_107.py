import numpy as np
from PIL import Image
import pytesseract

p = np.load('pieces.npz')['p320']
N = len(p)
gray = p.astype(np.float32).mean(3)
ink = (gray < 150).mean(2).astype(np.float32)
rich = ink.mean(1)
content = np.where((rich > 0.008) & (rich < 0.4))[0]  # text-like, not solid photo
print('content', len(content), flush=True)

ink_n = ink[content] - ink[content].mean(1, keepdims=True)
ink_n /= (np.linalg.norm(ink_n, axis=1, keepdims=True) + 1e-6)
M = ink_n @ ink_n.T

# greedy clustering
assigned = np.full(len(content), -1)
clusters = []
order = np.argsort(-rich[content])  # start with richest
for li in order:
    if assigned[li] >= 0:
        continue
    mates = np.where((M[li] > 0.45) & (assigned < 0))[0]
    if len(mates) < 3:
        continue
    cid = len(clusters)
    assigned[mates] = cid
    clusters.append(mates)
print('clusters', len(clusters), 'sizes', sorted([len(c) for c in clusters], reverse=True)[:15], flush=True)

# within each cluster, greedy order by edge SSD
L = p[:, :, 1:3, :].astype(np.float32).mean(2).reshape(N, -1)
R = p[:, :, -3:-1, :].astype(np.float32).mean(2).reshape(N, -1)

def order_cluster(local_idxs):
    ids = content[local_idxs]
    n = len(ids)
    if n > 60:
        ids = ids[:60]
        n = 60
    # SSD matrix using both orients is expensive; use as-stored and also try flip of whole result
    Rf = R[ids]
    Lf = L[ids]
    aa = (Rf*Rf).sum(1)[:, None]
    bb = (Lf*Lf).sum(1)[None, :]
    ssd = aa + bb - 2*(Rf @ Lf.T)
    np.fill_diagonal(ssd, 1e18)
    # greedy path: start at piece with weakest left match (margin piece)
    # start from the one whose best left-match SSD is worst (likely a left edge)
    best_left = ssd.min(0)  # for each as a left-target, best incoming
    start = int(np.argmax(best_left))
    used = np.zeros(n, bool)
    path = [start]
    used[start] = True
    for _ in range(n-1):
        cur = path[-1]
        s = ssd[cur].copy()
        s[used] = 1e18
        nxt = int(np.argmin(s))
        if s[nxt] > 1e17:
            break
        path.append(nxt)
        used[nxt] = True
    return [ids[i] for i in path]

# render top clusters and OCR
results = []
for ci, cl in enumerate(clusters[:12]):
    if len(cl) < 4:
        continue
    path = order_cluster(cl)
    parts = [p[i][:, 1:-1] for i in path]
    img = np.concatenate(parts, axis=1)
    # limit width for OCR
    big = np.repeat(np.repeat(img, 2, 0), 2, 1)
    im = Image.fromarray(big)
    t1 = pytesseract.image_to_string(im, config='--psm 6').strip()
    t2 = pytesseract.image_to_string(im.rotate(180), config='--psm 6').strip()
    print(f'=== cluster {ci} n={len(path)} ===')
    print('UP:', t1[:300].replace('\n',' | '))
    print('DN:', t2[:300].replace('\n',' | '))
    if ci < 4:
        Image.fromarray(img).save(f'rowasm_{ci}.png')
print('done')
