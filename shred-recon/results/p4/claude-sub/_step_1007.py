
import numpy as np, cv2
im=cv2.imread('tray.png'); m=cv2.imread('m.png')
a=np.hstack([im[5900:7500,5300:6500],m[5900:7500,5300:6500]])
cv2.imwrite('c2.png',a)
