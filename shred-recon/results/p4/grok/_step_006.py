import numpy as np
from PIL import Image

img = Image.open('tray.png')
# sample several regions
# wood area - let's find a wood-only region by looking at the small image
# From the overview, edges of the tray image might be pure wood
arr_edge = np.array(img.crop((0, 0, 400, 400)))
print('corner mean', arr_edge.mean(axis=(0,1)), 'std', arr_edge.std(axis=(0,1)))

# Let's compute a wood color model from borders
border = np.concatenate([
    np.array(img.crop((0, 0, 7811, 30))).reshape(-1, 3),
    np.array(img.crop((0, 7781, 7811, 7811))).reshape(-1, 3),
    np.array(img.crop((0, 0, 30, 7811))).reshape(-1, 3),
    np.array(img.crop((7781, 0, 7811, 7811))).reshape(-1, 3),
])
print('border shape', border.shape)
print('border mean', border.mean(0), 'std', border.std(0))
print('border min', border.min(0), 'max', border.max(0))

# Check if borders are pure wood
print('bright pixels in border', (border.mean(1) > 200).sum())
