import numpy as np
from PIL import Image
warped = np.array(Image.open('piece_full.png'))
print(warped.shape)
arrw = warped.astype(np.int16)
devw = np.maximum(np.abs(arrw[:,:,0]-arrw[:,:,1]-50), np.abs(arrw[:,:,1]-arrw[:,:,2]-48))
paper = devw > 8
col_frac = paper.mean(axis=0)
print('col paper fraction (every 10):')
for i in range(0, len(col_frac), 10):
    print(f'{i:3d}: {col_frac[i]:.2f}', end='  ')
    if i % 100 == 90:
        print()
print()
print('col frac > 0.5 count', (col_frac>0.5).sum(), 'of', len(col_frac))
print('row frac > 0.5 count', (paper.mean(axis=1)>0.5).sum())
# save a scaled version for viewing (scale x3 on short dim)
scaled = np.repeat(warped, 3, axis=0)
Image.fromarray(scaled).save('piece_full_x3.png')
print('saved scaled', scaled.shape)
