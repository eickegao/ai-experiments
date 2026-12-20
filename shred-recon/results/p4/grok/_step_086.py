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
        # crop contaminated edges
        piece = piece[:, 1:-1]
        vis = np.repeat(piece, scale_w, axis=1)
        parts.append(vis)
    return np.concatenate(parts, axis=1)

# find chains that have text (dark pixels, not solid color)
for ci, ch in enumerate(chains[:25]):
    img = render_chain(ch)
    gray = img.mean(2)
    dark_frac = (gray < 80).mean()
    color_std = img.std()
    print(f'chain {ci:2d} len={len(ch):2d} dark={dark_frac:.3f} std={color_std:.1f}')
    if dark_frac > 0.01 and len(ch) >= 3:
        Image.fromarray(img).save(f'textchain_{ci}.png')
