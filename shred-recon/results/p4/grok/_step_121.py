import numpy as np
from PIL import Image
p = np.load('pieces.npz')['p320']
chains = np.load('chains320.npy', allow_pickle=True)
orient = np.load('orient320.npy')

def render_unmirrored(chain, scale=4):
    parts = []
    for i in chain:
        piece = p[i]
        if orient[i] == 1:
            piece = piece[::-1, ::-1]
        piece = piece[:, 1:-1][:, ::-1]
        parts.append(piece)
    parts = parts[::-1]
    img = np.concatenate(parts, axis=1)
    return np.repeat(np.repeat(img, scale, 0), scale, 1)

# chain 15 (Labor), chain 1 (yellow doodle), chain 8 (doodle colors)
for ci in [15, 1, 8, 18, 13]:
    img = render_unmirrored(chains[ci], 3)
    Image.fromarray(img).save(f'um_{ci}.png')
    print(ci, img.shape)
