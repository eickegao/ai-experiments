import numpy as np
from PIL import Image
p = np.load('pieces.npz')['p320']
# find pieces with black rectangular borders (doodle box) - long black runs
gray = p.astype(np.float32).mean(3)
# black pixels
black = gray < 40
# pieces with significant black and white (line art)
bf = black.mean((1,2))
white = (gray > 240).mean((1,2))
lineart = np.where((bf > 0.02) & (bf < 0.3) & (white > 0.4))[0]
print('lineart', len(lineart))
# montage
sel = lineart[:18]
thumbs = [np.repeat(p[i], 3, axis=1) for i in sel]
rows = []
for r0 in range(0, len(thumbs), 6):
    row = thumbs[r0:r0+6]
    rows.append(np.hstack(row))
w = max(rr.shape[1] for rr in rows)
rows = [np.pad(rr, ((0,0),(0,w-rr.shape[1]),(0,0))) for rr in rows]
Image.fromarray(np.vstack(rows)).save('lineart.png')
print('saved', len(sel))
