import numpy as np
from PIL import Image
warped = np.array(Image.open('debug_piece.png'))
# this is 3x repeated in height. reload logic... the file is stretched.
# Just recompute from the concept on the saved non-stretched? I didn't save it.
# Let's analyze the stretched one: height is 3x, so paper rows are the white band.
print(warped.shape)
# find paper rows (bright or non-wood)
r = warped[:,:,0].astype(int)
g = warped[:,:,1].astype(int)
b = warped[:,:,2].astype(int)
dev = np.maximum(np.abs(r-g-50), np.abs(g-b-48))
# column fraction dev>15 in the middle rows
mid = dev[60:140]  # middle of stretched
col_frac = (mid > 15).mean(0)
# print runs
paper_cols = np.where(col_frac > 0.5)[0]
print('paper cols', paper_cols.min(), paper_cols.max(), 'len', paper_cols.max()-paper_cols.min()+1)
print('frac at ends', col_frac[:20], '...', col_frac[-20:])
