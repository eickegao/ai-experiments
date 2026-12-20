import numpy as np
from PIL import Image
p = np.load('pieces.npz')['p320']
r, g, b = [p[:,:,:,k].astype(np.float32) for k in range(3)]
blue = (b > 70) & (b > r + 25) & (b > g + 5)
blue_frac = blue.mean((1,2))
# texture: std of blue channel within blue pixels
cands = np.where(blue_frac > 0.4)[0]
print('cands', len(cands))
flat = []
for i in cands:
    vals = b[i][blue[i]]
    if len(vals) < 100:
        continue
    if vals.std() < 25 and vals.mean() < 180:
        flat.append(i)
print('flat dark blue', len(flat))
# also include pieces with white text on blue even if blue_frac lower
# montage
sel = flat[:30]
if sel:
    thumbs = [np.repeat(p[i], 3, axis=1) for i in sel]
    rows = []
    for r0 in range(0, len(thumbs), 5):
        row = thumbs[r0:r0+5]
        rows.append(np.hstack(row))
    w = max(rr.shape[1] for rr in rows)
    rows = [np.pad(rr, ((0,0),(0,w-rr.shape[1]),(0,0))) for rr in rows]
    Image.fromarray(np.vstack(rows)).save('flatblue.png')
    print('saved', len(sel))
print('flat ids', flat[:20])
