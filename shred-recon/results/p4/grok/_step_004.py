import numpy as np
from PIL import Image

# Load a crop to understand colors and piece appearance
img = Image.open('tray.png')
# take a region that has pieces - from the small image, pieces are everywhere
# Let's look at top-left area at full res, downscaled a bit
crop = img.crop((200, 200, 1200, 1000))
crop.save('crop_sample.png')
print(crop.size)
arr = np.array(crop)
print(arr.mean(axis=(0,1)), arr.std(axis=(0,1)))
# wood vs paper: paper is bright, wood is brown
# check brightness distribution
gray = arr.mean(axis=2)
print('gray percentiles', np.percentile(gray, [1,5,10,25,50,75,90,95,99]))
