
import numpy as np, pickle, cv2
OP=np.load('OP.npy')
a=cv2.imread('ansall.png')
left=a[30:110,700:840]; right=a[30:110,0:100]
j=np.hstack([left,np.full((80,6,3),0,np.uint8),right])
j=cv2.resize(j,None,fx=4,fy=4,interpolation=cv2.INTER_CUBIC)
r14=a[640:960,0:256][::-1,::-1]
r14=cv2.resize(r14,None,fx=3,fy=3,interpolation=cv2.INTER_CUBIC)
H=max(j.shape[0],r14.shape[0])
canvas=np.full((j.shape[0]+r14.shape[0]+10,max(j.shape[1],r14.shape[1]),3),60,np.uint8)
canvas[:j.shape[0],:j.shape[1]]=j; canvas[j.shape[0]+10:,:r14.shape[1]]=r14
cv2.imwrite('zoom.png',canvas); print(canvas.shape)
