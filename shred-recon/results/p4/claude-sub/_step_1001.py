
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
im=Image.open('tray.png');print(im.size,im.mode)
im.resize((im.width//6,im.height//6)).save('small.png')
im.crop((1000,1000,2200,2200)).save('crop.png')
