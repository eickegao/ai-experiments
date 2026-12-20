import numpy as np
from PIL import Image
p = np.load('pieces.npz')['p320']
piece = p[16]
vis = np.repeat(piece, 8, axis=1)
Image.fromarray(vis).save('ruled.png')
# check if lines are horizontal: for each line row, is the darkness uniform?
gray = piece.mean(2)
# find line rows
line_rows = np.where(gray.mean(1) < 200)[0]
print('line rows', line_rows)
print('piece mean', piece.mean(axis=(0,1)))
# also save a few more ruled pieces
for i in [16, 8, 9]:
    Image.fromarray(np.repeat(p[i], 6, axis=1)).save(f'ruled_{i}.png')
print('saved')
