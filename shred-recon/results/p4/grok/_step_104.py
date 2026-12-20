import numpy as np
from PIL import Image
import pytesseract

p = np.load('pieces.npz')['p320']
chains = np.load('chains320.npy', allow_pickle=True)
orient = np.load('orient320.npy')

def render(chain):
    parts = []
    for i in chain:
        piece = p[i]
        if orient[i] == 1:
            piece = piece[::-1, ::-1]
        piece = piece[:, 1:-1]
        parts.append(piece)
    return np.concatenate(parts, axis=1)

# OCR the longer chains
for ci, ch in enumerate(chains[:15]):
    img = render(ch)
    # upscale for OCR
    big = np.repeat(np.repeat(img, 2, axis=0), 2, axis=1)
    im = Image.fromarray(big)
    # try both orientations
    t1 = pytesseract.image_to_string(im, config='--psm 6').strip()
    t2 = pytesseract.image_to_string(im.rotate(180), config='--psm 6').strip()
    if t1 or t2:
        print(f'--- chain {ci} len {len(ch)} ---')
        print('UP:', repr(t1[:200]))
        print('DN:', repr(t2[:200]))
