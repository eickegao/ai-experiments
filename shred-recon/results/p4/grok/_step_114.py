import numpy as np
from PIL import Image
im = np.array(Image.open('assembly.png'))
print(im.shape)
# the view was scaled. text appeared in the lower-middle. 
# save crops upscaled
for name, y0, y1 in [('a', 700, 1000), ('b', 1000, 1300), ('c', 400, 700), ('d', 1300, 1600)]:
    crop = im[y0:y1]
    big = np.repeat(np.repeat(crop, 3, 0), 3, 1)
    Image.fromarray(big).save(f'asm_{name}.png')
    print(name, big.shape)
