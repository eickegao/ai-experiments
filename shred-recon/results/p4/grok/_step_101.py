import numpy as np
from PIL import Image
p = np.load('pieces.npz')['p320']
# dark blue header: high blue, low red in a significant portion, plus some white
r, g, b = p[:,:,:,0].astype(int), p[:,:,:,1].astype(int), p[:,:,:,2].astype(int)
blue = (b > 80) & (b > r + 30) & (b > g + 10)
white = (r > 230) & (g > 230) & (b > 230)
blue_frac = blue.mean((1,2))
white_frac = white.mean((1,2))
# header pieces: substantial blue
header = np.where(blue_frac > 0.3)[0]
print('blue-heavy', len(header), 'blue_frac>0.5', (blue_frac>0.5).sum())
# pieces with both blue and white text
both = np.where((blue_frac > 0.15) & (white_frac > 0.02) & (white_frac < 0.7))[0]
print('blue+white', len(both))

# save a montage of blue+white pieces
sel = both[:24]
thumbs = [np.repeat(p[i], 3, axis=1) for i in sel]
# pad to same? they're all 320x96 after repeat
rows = []
for r0 in range(0, len(thumbs), 6):
    row = thumbs[r0:r0+6]
    rows.append(np.hstack(row))
if rows:
    # different row widths
    w = max(r.shape[1] for r in rows)
    rows = [np.pad(r, ((0,0),(0,w-r.shape[1]),(0,0))) if r.shape[1]<w else r for r in rows]
    sheet = np.vstack(rows)
    Image.fromarray(sheet).save('headers.png')
    print('saved', sheet.shape, 'n', len(sel))
