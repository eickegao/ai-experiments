import numpy as np
from PIL import Image

p = np.load('pieces.npz')['p320']
chains = [c for c in np.load('chains320.npy', allow_pickle=True) if len(c) >= 3]
orient = np.load('orient320.npy')

def piece_img(i):
    im = p[i]
    if orient[i] == 1:
        im = im[::-1, ::-1].copy()
    return im[:, 1:-1]  # drop contaminated edges, width 30

# Recompute best vertical links (mutual-ish, lowest ssd)
def strip(chain, which):
    cols = []
    for i in chain:
        im = p[i]
        if orient[i] == 1:
            im = im[::-1, ::-1]
        cols.append(im[1:4].mean(0) if which=='top' else im[-4:-1].mean(0))
    return np.concatenate(cols, 0).astype(np.float32)

links = []
for i, ci in enumerate(chains):
    bot = strip(ci, 'bot')
    for j, cj in enumerate(chains):
        if i == j: continue
        top = strip(cj, 'top')
        best = None
        for off in range(-len(cj)+1, len(ci)):
            a0 = max(0, off); b0 = max(0, -off)
            ov = min(len(ci)-a0, len(cj)-b0)
            if ov < 2: continue
            pa = bot[a0*32:(a0+ov)*32]
            pb = top[b0*32:(b0+ov)*32]
            ssd = float(((pa-pb)**2).mean())
            if best is None or ssd < best[0]:
                best = (ssd, off, ov)
        if best and best[0] < 30:
            links.append((best[0], i, j, best[1], best[2]))
links.sort()

# greedy place chains on a grid
# position of chain: (row, col_of_first_piece)
placed = {}  # chain idx -> (row, col)
# place first chain
# use best links
used_below = set()
used_above = set()
accepted = []
for ssd, i, j, off, ov in links:
    if i in used_below or j in used_above:
        continue
    # consistency if both placed
    if i in placed and j in placed:
        ri, ci = placed[i]
        rj, cj = placed[j]
        if rj == ri+1 and cj == ci+off:
            used_below.add(i); used_above.add(j)
            accepted.append((ssd, i, j, off))
        continue
    if i in placed and j not in placed:
        ri, ci = placed[i]
        placed[j] = (ri+1, ci+off)
        used_below.add(i); used_above.add(j)
        accepted.append((ssd, i, j, off))
    elif j in placed and i not in placed:
        rj, cj = placed[j]
        placed[i] = (rj-1, cj-off)
        used_below.add(i); used_above.add(j)
        accepted.append((ssd, i, j, off))
    elif i not in placed and j not in placed:
        # start new component only if ssd very low
        if ssd < 15 and len(placed) == 0:
            placed[i] = (0, 0)
            placed[j] = (1, off)
            used_below.add(i); used_above.add(j)
            accepted.append((ssd, i, j, off))

print('placed chains', len(placed), 'accepted', len(accepted))
for a in accepted[:20]:
    print(a)

# render the component
if placed:
    # also include chains that are placed
    rows = {}
    for ci, (r, c) in placed.items():
        rows.setdefault(r, []).append((c, ci))
    print('rows', {r: [(c, len(chains[ci])) for c, ci in v] for r, v in rows.items()})
    # build canvas
    minr = min(placed.values(), key=lambda t: t[0])[0]
    maxr = max(placed.values(), key=lambda t: t[0])[0]
    minc = min(c for r, c in placed.values())
    # also account for chain lengths
    maxc = max(c + len(chains[ci]) for ci, (r, c) in placed.items())
    print('grid rows', minr, maxr, 'cols', minc, maxc)
    H = (maxr-minr+1)*320
    W = (maxc-minc)*30
    canvas = np.full((H, max(W, 30), 3), 255, np.uint8)
    for ci, (r, c) in placed.items():
        for k, pid in enumerate(chains[ci]):
            im = piece_img(pid)
            y = (r-minr)*320
            x = (c-minc+k)*30
            if x+30 <= canvas.shape[1] and y+320 <= canvas.shape[0]:
                canvas[y:y+320, x:x+im.shape[1]] = im[:, :canvas.shape[1]-x]
    Image.fromarray(canvas).save('assembly.png')
    print('saved assembly', canvas.shape)
