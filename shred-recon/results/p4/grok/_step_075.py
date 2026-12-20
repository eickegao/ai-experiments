import numpy as np
from PIL import Image
p = np.load('pieces.npz')['p320']
# find pieces with lots of dark text-like pixels (not solid color)
gray = p.astype(np.float32).mean(3)
dark = (gray < 100).mean(axis=(1, 2))
# not too dark (not a solid bar)
order = np.argsort(dark)
# pick pieces with moderate dark fraction (text)
cands = np.where((dark > 0.03) & (dark < 0.15))[0]
print('text-like', len(cands))
rng = np.random.default_rng(3)
sel = rng.choice(cands, size=6, replace=False)
strips = []
for i in sel:
    vis = np.repeat(p[i], 4, axis=1)
    strips.append(vis)
sheet = np.hstack(strips)
Image.fromarray(sheet).save('text_samples.png')
print('saved', sheet.shape, 'idxs', sel)
