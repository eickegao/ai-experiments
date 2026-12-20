import cv2,numpy as np
a=cv2.imread('tray.png'); b,g,r=cv2.split(a); d=cv2.subtract(r,b);print(np.percentile(d[::10],[10,25,50,75,90,98,99]));print(a[::15,50]);print(a[300,680:760:2])