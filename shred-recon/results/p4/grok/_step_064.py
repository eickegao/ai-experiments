import numpy as np
from PIL import Image
data = np.load('pieces.npz')
p = data['p320']
# pick pieces with content and save a strip of 6 pieces, width scaled x4
rng = np.random.default_rng(1)
idxs = rng.choice(len(p), size=8, replace=False)
strips = []
for i in idxs:
    piece = p[i]  # (320, 32, 3)
    # scale width x4
    vis = np.repeat(piece, 4, axis=1)
    strips.append(vis)
    print(i, 'left std', piece[:,0].std(), 'right std', piece[:,-1].std(),
          'left mean', piece[:,0].mean(), 'col0 unique-ish', piece[:,0].reshape(-1,3)[:3])
sheet = np.hstack(strips)
# too tall (320), save top 200 and a middle
Image.fromarray(sheet[:180]).save('edges_top.png')
Image.fromarray(sheet[140:280]).save('edges_mid.png')
print('saved', sheet.shape)
