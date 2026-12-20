import numpy as np
from PIL import Image

img = Image.open('tray.png')
# sample the crop we looked at
arr = np.array(img.crop((200, 200, 1200, 1000))).astype(np.int16)
rg = arr[:,:,0] - arr[:,:,1]
gb = arr[:,:,1] - arr[:,:,2]
print('rg unique-ish mean', rg.mean(), 'std', rg.std())
print('gb mean', gb.mean(), 'std', gb.std())

# wood-like: rg close to 50 and gb close to 48
wood = (np.abs(rg - 50) <= 3) & (np.abs(gb - 48) <= 3)
print('wood fraction', wood.mean())
print('nonwood fraction', 1-wood.mean())

# check deviation distribution
dev = np.maximum(np.abs(rg - 50), np.abs(gb - 48))
print('dev percentiles', np.percentile(dev, [50, 75, 90, 95, 99, 99.5]))

# save mask
mask = (~wood).astype(np.uint8) * 255
Image.fromarray(mask).save('mask_sample.png')
print('saved mask')
