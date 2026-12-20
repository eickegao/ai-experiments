
import numpy as np, cv2
im=cv2.imread('tray.png')
hsv=cv2.cvtColor(im,cv2.COLOR_BGR2HSV)
s=im[::8,::8].reshape(-1,3)
h=hsv[::8,::8].reshape(-1,3)
for c in range(3):
    print(np.percentile(s[:,c],[1,5,25,50,75,95,99]), np.percentile(h[:,c],[1,5,25,50,75,95,99]))
# candidate mask
bg=((hsv[...,0]>=8)&(hsv[...,0]<=22)&(hsv[...,1]>90)&(hsv[...,1]<190)&(hsv[...,2]>120))
m=(~bg).astype(np.uint8)
m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((5,5),np.uint8))
n,lab,st,cen=cv2.connectedComponentsWithStats(m)
a=st[1:,4]
print(n-1, np.percentile(a,[0,5,25,50,75,95,100]))
print(((a>7000)&(a<12500)).sum(), (a<7000).sum(), (a>12500).sum())
cv2.imwrite('mask_crop.png',m[1000:2200,1000:2200]*255)
