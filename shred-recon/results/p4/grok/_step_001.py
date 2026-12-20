import os
from PIL import Image
import numpy as np

print(os.listdir('.'))
img = Image.open('tray.png')
print(img.size, img.mode)
