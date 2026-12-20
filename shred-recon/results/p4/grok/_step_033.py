import numpy as np
from PIL import Image

img = np.array(Image.open('tray.png'))
# process in a way that doesn't use too much memory
r = img[:,:,0].astype(np.int16)
g = img[:,:,1].astype(np.int16)
b = img[:,:,2].astype(np.int16)
rg = r - g
gb = g - b
exact = (rg == 50) & (gb == 48)
off1 = (np.abs(rg-50) <= 1) & (np.abs(gb-48) <= 1) & ~exact
off2 = (np.abs(rg-50) <= 2) & (np.abs(gb-48) <= 2) & (np.abs(rg-50) > 1)
print('exact wood frac', exact.mean())
print('off by 1 frac', off1.mean())
print('off by 2 frac', off2.mean())
print('nonwood (dev>0) frac', (~exact).mean())
print('dev>2 frac', ((np.abs(rg-50)>2) | (np.abs(gb-48)>2)).mean())

# check a known fur region
fur = img[3650:3850, 2400:2650]
fr, fg, fb = fur[:,:,0].astype(int), fur[:,:,1].astype(int), fur[:,:,2].astype(int)
fd = np.maximum(np.abs(fr-fg-50), np.abs(fg-fb-48))
print('fur dev percentiles', np.percentile(fd, [0, 10, 25, 50, 75, 90, 100]))
print('fur exact frac', (fd==0).mean(), 'dev<=1', (fd<=1).mean(), 'dev<=2', (fd<=2).mean(), 'dev>2', (fd>2).mean())
