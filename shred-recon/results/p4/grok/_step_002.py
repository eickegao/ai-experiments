import numpy as np
from PIL import Image

img = Image.open('tray.png')
# downsample for analysis
small = img.resize((781, 781), Image.BOX)
arr = np.array(small)
print(arr.shape, arr.dtype)
print('mean', arr.mean(axis=(0,1)))
print('std', arr.std(axis=(0,1)))
# save a downscaled version for viewing
small.save('tray_small.png')
print('saved')
