import numpy as np
from PIL import Image
import pytesseract

p = np.load('pieces.npz')['p320']
chains = np.load('chains320.npy', allow_pickle=True)
orient = np.load('orient320.npy')

def render_unmirrored(chain):
    parts = []
    for i in chain:
        piece = p[i]
        if orient[i] == 1:
            piece = piece[::-1, ::-1]
        piece = piece[:, 1:-1]
        piece = piece[:, ::-1]  # unmirror
        parts.append(piece)
    # reverse order because left-right swapped
    parts = parts[::-1]
    return np.concatenate(parts, axis=1)

# OCR top chains unmirrored, both rotations
for ci, ch in enumerate(chains[:20]):
    if len(ch) < 3:
        continue
    img = render_unmirrored(ch)
    big = np.repeat(np.repeat(img, 3, 0), 3, 1)
    im = Image.fromarray(big)
    t1 = pytesseract.image_to_string(im, config='--psm 6').strip().replace('\n', ' | ')
    t2 = pytesseract.image_to_string(im.rotate(180), config='--psm 6').strip().replace('\n', ' | ')
    if len(t1) > 3 or len(t2) > 3:
        print(f'c{ci} n={len(ch)} UP:{t1[:150]}')
        print(f'   DN:{t2[:150]}')
