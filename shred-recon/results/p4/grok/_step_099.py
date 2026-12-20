import numpy as np
from PIL import Image
p = np.load('pieces.npz')['p320']
# classify
hsv_sat = []
for i in range(0, len(p), 1):
    piece = p[i].astype(np.float32)
    mx = piece.max(2)
    mn = piece.min(2)
    sat = ((mx - mn) / (mx + 1e-6)).mean()
    hsv_sat.append(sat)
hsv_sat = np.array(hsv_sat)
print('sat pct', np.percentile(hsv_sat, [50, 75, 90, 95, 99]))
# colorful pieces
colorful = np.where(hsv_sat > 0.15)[0]
print('colorful', len(colorful))
# montage of colorful pieces (small)
sel = colorful[:40]
thumbs = []
for i in sel:
    thumbs.append(np.repeat(p[i], 2, axis=1)[:, :64])
# grid 8 per row
rows = []
for r in range(0, len(thumbs), 8):
    row = thumbs[r:r+8]
    while len(row) < 8:
        row.append(np.zeros_like(thumbs[0]))
    rows.append(np.hstack(row))
sheet = np.vstack(rows)
Image.fromarray(sheet).save('colorful.png')
print('saved colorful', sheet.shape)
