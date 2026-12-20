import numpy as np
from PIL import Image
p = np.load('pieces.npz')['p320']
# find lined paper pieces: have horizontal blue-ish lines
# blue lines: B > R, B > G, and not too dark
def line_profile(piece):
    # detect bluish or gray horizontal lines
    r, g, b = piece[:,:,0].astype(int), piece[:,:,1].astype(int), piece[:,:,2].astype(int)
    # line rows: not white
    white = (r > 245) & (g > 245) & (b > 245)
    # fraction nonwhite per row
    nw = 1 - white.mean(1)
    return nw

# find pieces with periodic line structure
scores = []
for i in range(len(p)):
    prof = line_profile(p[i])
    # peaks
    peaks = np.where(prof > 0.3)[0]
    if len(peaks) < 3:
        continue
    # cluster peaks into line groups
    breaks = np.where(np.diff(peaks) > 3)[0]
    groups = np.split(peaks, breaks+1)
    if len(groups) < 3:
        continue
    centers = [g.mean() for g in groups if len(g) >= 1]
    if len(centers) < 3:
        continue
    spacings = np.diff(centers)
    scores.append((i, len(centers), np.median(spacings), spacings.std(), centers))

print('lined pieces', len(scores))
if scores:
    meds = [s[2] for s in scores]
    print('spacing median pct', np.percentile(meds, [10,25,50,75,90]))
    print('examples:')
    for s in scores[:8]:
        print(f'  piece {s[0]} nlines={s[1]} med_space={s[2]:.1f} std={s[3]:.1f} centers={[round(c) for c in s[4][:8]]}')
