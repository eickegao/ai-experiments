import numpy as np
from PIL import Image
warped = np.array(Image.open('debug_piece.png'))
r = warped[:,:,0].astype(int)
g = warped[:,:,1].astype(int)
b = warped[:,:,2].astype(int)
dev = np.maximum(np.abs(r-g-50), np.abs(g-b-48))
mid = dev[70:130]
col_frac = (mid > 20).mean(0)
# print around left boundary (col 15-35) and right (330-355)
print('LEFT')
for i in range(15, 35):
    print(i, f'{col_frac[i]:.2f}')
print('RIGHT')
for i in range(330, 355):
    print(i, f'{col_frac[i]:.2f}')
