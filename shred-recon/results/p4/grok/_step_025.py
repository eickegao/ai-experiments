import numpy as np
from PIL import Image
import cv2

img = np.array(Image.open('tray.png'))
# sample a clearly white piece interior from the zoom we saw
# Let's find pixels that are very close to white and see their exact values
# Take a region we know has white paper
region = img[300:450, 300:600]
# find near-white pixels
white = (region[:,:,0] > 240) & (region[:,:,1] > 240) & (region[:,:,2] > 240)
vals = region[white]
print('n white', len(vals))
# unique colors
uniq, counts = np.unique(vals, axis=0, return_counts=True)
order = np.argsort(-counts)
print('top colors:')
for i in order[:15]:
    print(uniq[i], counts[i])
print('n unique near-white', len(uniq))
