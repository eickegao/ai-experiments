import numpy as np
p = np.load('pieces.npz')['p320']
# for each column index, what fraction of pieces have that column mostly near-white or clearly not brown-tinted
# brown tint: R>G>B and R-B > 15 and not pure content
def brownish(col):
    # col (N, 320, 3)
    r, g, b = col[:,:,0], col[:,:,1], col[:,:,2]
    # brownish if r>g>b and r-b > 12 and r < 250
    return ((r > g+2) & (g > b+2) & (r - b > 12) & (r < 252)).mean(axis=1)

print('fraction of pixels brownish by column (mean over pieces):')
for c in [0, 1, 2, 3, 4, 15, 16, 27, 28, 29, 30, 31]:
    col = p[:, :, c, :]
    br = ((col[:,:,0] > col[:,:,1]+2) & (col[:,:,1] > col[:,:,2]+2) & (col[:,:,0] - col[:,:,2] > 12) & (col[:,:,0] < 252))
    print(f'  col {c:2d}: brownish frac {br.mean():.3f}  mean RGB {col.mean(axis=(0,1)).astype(int)}')
