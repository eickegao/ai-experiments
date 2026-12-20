import cv2 as c,numpy as np;from scipy.spatial import cKDTree as KD
pal=np.array([[255,255,255],[10,214,255],[3,183,255],[143,157,42],[70,57,230],[83,70,38],[255,134,58],[34,34,34],[236,56,131],[7,86,251],[97,162,244]])
im=c.imread('page4.png');dist,k=KD(pal).query(im);mask=np.ones(im.shape[:2],bool);mask[950:1280,180:1100]=0;mask[1980:2100,170:690]=0
print(np.percentile(dist[mask],[90,95,96,97,98,99,99.5,99.9,99.99,100]));print((dist[mask]>50).sum());print(np.argwhere((dist>50)&mask)[:50]);print([(p.tolist(),np.mean(im[mask&(k==j)],0).round(2).tolist()) for j,p in enumerate(pal)])