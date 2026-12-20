from PIL import Image
a=Image.open('tray.png');print(a.size);a.crop((0,0,1400,1000)).save('a.png')