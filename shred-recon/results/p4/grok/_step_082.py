import numpy as np
from PIL import Image
p = np.load('pieces.npz')['p320']
chains = np.load('chains320.npy', allow_pickle=True)
orient = np.load('orient320.npy')

def render_chain(chain, scale_w=3):
    parts = []
    for i in chain:
        piece = p[i]
        if orient[i] == 1:
            piece = piece[::-1, ::-1]
        vis = np.repeat(piece, scale_w, axis=1)
        parts.append(vis)
    return np.concatenate(parts, axis=1)

# render top 6 chains
imgs = []
for ci, ch in enumerate(chains[:6]):
    img = render_chain(ch, 3)
    print(ci, 'len', len(ch), 'shape', img.shape)
    Image.fromarray(img).save(f'chain_{ci}.png')
print('done')
