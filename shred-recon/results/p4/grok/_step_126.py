import numpy as np
from PIL import Image
p = np.load('pieces.npz')['p320']
chains = np.load('chains320.npy', allow_pickle=True)
orient = np.load('orient320.npy')
ch = chains[15]

def render(flip_piece, reverse, flip_orient_extra=False):
    parts = []
    for i in ch:
        piece = p[i].copy()
        if orient[i] == 1:
            piece = piece[::-1, ::-1]
        piece = piece[:, 1:-1]
        if flip_piece:
            piece = piece[:, ::-1]
        parts.append(piece)
    if reverse:
        parts = parts[::-1]
    img = np.concatenate(parts, axis=1)
    # crop the text region - bottom portion where Labor was
    return img

for fp, rev in [(False, False), (True, False), (False, True), (True, True)]:
    img = render(fp, rev)
    # save the lower third upscaled
    h = img.shape[0]
    crop = img[int(h*0.6):]
    big = np.repeat(np.repeat(crop, 3, 0), 3, 1)
    Image.fromarray(big).save(f'lab_{int(fp)}_{int(rev)}.png')
print('saved variants', img.shape)
