import numpy as np
from PIL import Image
p = np.load('pieces.npz')['p320']
# piece 948 from the selection - the last one with black text
piece = p[948]
vis = np.repeat(piece, 6, axis=1)
Image.fromarray(vis).save('zoom_text.png')
# also the flipped version
vis2 = np.repeat(piece[::-1, ::-1], 6, axis=1)
Image.fromarray(vis2).save('zoom_text_flip.png')
# and a handwriting one
piece2 = p[131]
Image.fromarray(np.repeat(piece2, 6, axis=1)).save('zoom_hw.png')
Image.fromarray(np.repeat(piece2[::-1, ::-1], 6, axis=1)).save('zoom_hw_flip.png')
print('saved')
