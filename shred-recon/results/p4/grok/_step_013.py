import numpy as np
from PIL import Image
import cv2

img = np.array(Image.open('tray.png'))
# pick a piece from the earlier crop around (200,200)-(1200,1000)
# Let's find a contour in that region and zoom in on its edge
arr = img.astype(np.int16)
rg = np.abs(arr[:,:,0].astype(int) - arr[:,:,1] - 50)
gb = np.abs(arr[:,:,1].astype(int) - arr[:,:,2] - 48)
dev = np.maximum(rg, gb)

# zoom a small region that has a piece edge - from the sample, there's a piece around the top left
# Let me save a 200x200 zoom of a piece with both mask overlay
region = img[250:450, 250:550]
Image.fromarray(region).save('zoom_piece.png')
# also save with higher zoom of an edge
print(region.shape)
# print some pixel values along a row that crosses paper and wood
# find a row with both
sub = img[300:400, 300:500]
print('sample row 50 of sub:')
row = sub[50]
# print where it transitions
gray = row.mean(axis=1)
print('gray', gray.astype(int))
