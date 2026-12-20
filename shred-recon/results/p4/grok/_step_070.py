import numpy as np
from PIL import Image
p = np.load('pieces.npz')['p320']

def show_pair(i, j, flip_j, shift, name):
    a = p[i]
    b = p[j]
    if flip_j:
        b = b[::-1, ::-1]
    # apply shift to b vertically for display
    if shift > 0:
        b = np.pad(b, ((shift, 0), (0, 0), (0, 0)))[:320]
    elif shift < 0:
        b = np.pad(b, ((0, -shift), (0, 0), (0, 0)))[-shift:]
        if b.shape[0] < 320:
            b = np.pad(b, ((0, 320-b.shape[0]), (0,0), (0,0)))
    # scale width x3
    av = np.repeat(a, 3, axis=1)
    bv = np.repeat(b, 3, axis=1)
    # red line between
    sep = np.zeros((320, 3, 3), np.uint8)
    sep[:] = (255, 0, 0)
    pair = np.concatenate([av, sep, bv], axis=1)
    Image.fromarray(pair).save(name)
    print('saved', name, pair.shape)

# top matches from before:
# (149, L1, shift -1, neighbor 960, self 226)  -- L1 means neighbor is flipped
# (290, L1, -1, 1120, 785)
# (11296, L0, 1, 1028, 290)
show_pair(226, 960, True, -1, 'pair1.png')
show_pair(785, 1120, True, -1, 'pair2.png')
show_pair(290, 1028, False, 1, 'pair3.png')
print('done')
