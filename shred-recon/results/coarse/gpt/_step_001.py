import cv2 as c,numpy as np
a=c.imread('tray.png');print(a.shape);c.imwrite('small.jpg',c.resize(a,None,fx=.18,fy=.18))