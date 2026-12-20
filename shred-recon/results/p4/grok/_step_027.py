import numpy as np
from PIL import Image

img = Image.open('tray.png')
# crop around the short fragments to see what's going on
crops = [
    (2400, 3650, 2650, 3850, 'frag1'),
    (4300, 6400, 4600, 6700, 'frag2'),
    (6100, 800, 6400, 1100, 'frag3'),
    (4700, 5300, 5000, 5600, 'frag4'),
]
for x0,y0,x1,y1,name in crops:
    c = img.crop((x0,y0,x1,y1))
    c.save(f'{name}.png')
    print(name, c.size)
