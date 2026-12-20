import numpy as np
from PIL import Image

img = np.array(Image.open('frag1.png'))
print(img.shape)
# print a horizontal scan through the fur piece
# the fur piece is in the upper portion, going diagonally
# let's compute gradient magnitude
gray = img.mean(axis=2)
# show a few rows
print('--- row 40 ---')
print(img[40, 80:180])
print('gray', gray[40, 80:180].astype(int))
