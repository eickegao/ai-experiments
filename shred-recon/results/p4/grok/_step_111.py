import numpy as np
from PIL import Image

p = np.load('pieces.npz')['p320']
chains = list(np.load('chains320.npy', allow_pickle=True))
orient = np.load('orient320.npy')

def piece_img(i):
    im = p[i]
    if orient[i] == 1:
        im = im[::-1, ::-1]
    return im

# vertical edge: bottom 2 rows vs top 2 rows, for a chain
# Try to match chain bottoms to chain tops
def chain_strip(chain, which):
    # which = 'top' or 'bot'
    cols = []
    for i in chain:
        im = piece_img(i)
        if which == 'top':
            cols.append(im[1:4].mean(0))  # (32, 3) approx, piece width 32
        else:
            cols.append(im[-4:-1].mean(0))
    return np.concatenate(cols, axis=0)  # (len*32, 3)

# only chains len>=3
longc = [c for c in chains if len(c) >= 3]
print('long chains', len(longc))

# compute pairwise vertical match for offsets
matches = []
for i, ci in enumerate(longc):
    bot = chain_strip(ci, 'bot').astype(np.float32)
    for j, cj in enumerate(longc):
        if i == j:
            continue
        top = chain_strip(cj, 'top').astype(np.float32)
        # try column offsets in pieces
        best = None
        for off in range(-len(cj)+1, len(ci)):
            # overlap in piece units
            # ci piece k aligns with cj piece k-off
            a0 = max(0, off)
            b0 = max(0, -off)
            overlap = min(len(ci)-a0, len(cj)-b0)
            if overlap < 2:
                continue
            # pixel overlap
            pa = bot[a0*32:(a0+overlap)*32]
            pb = top[b0*32:(b0+overlap)*32]
            if pa.shape != pb.shape or pa.size == 0:
                continue
            ssd = ((pa-pb)**2).mean()
            if best is None or ssd < best[0]:
                best = (ssd, off, overlap)
        if best and best[0] < 400:
            matches.append((best[0], i, j, best[1], best[2]))

matches.sort()
print('vertical matches', len(matches))
for m in matches[:15]:
    print(f'  ssd={m[0]:.1f} chain{m[1]}(len{len(longc[m[1]])}) above chain{m[2]}(len{len(longc[m[2]])}) off={m[3]} ov={m[4]}')
