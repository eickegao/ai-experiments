
import numpy as np, cv2
im=cv2.imread('tray.png')
hsv=cv2.cvtColor(im,cv2.COLOR_BGR2HSV)
bg=((hsv[...,0]>=8)&(hsv[...,0]<=22)&(hsv[...,1]>90)&(hsv[...,1]<190)&(hsv[...,2]>120))
m=(~bg).astype(np.uint8)
m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((5,5),np.uint8))
cv2.imwrite('m.png',m*255)
n,lab,st,cen=cv2.connectedComponentsWithStats(m)
dims=[]
odd=[]
for i in range(1,n):
    a=st[i,4]
    if a<300: continue
    x,y,w,h=st[i,:4]
    pts=cv2.findNonZero((lab[y:y+h,x:x+w]==i).astype(np.uint8))
    (cx,cy),(rw,rh),ang=cv2.minAreaRect(pts)
    L,W=max(rw,rh),min(rw,rh)
    dims.append((L,W,a))
    if not(300<L<335 and 28<W<42): odd.append((i,x,y,w,h,round(L),round(W),a))
dims=np.array(dims)
ok=(dims[:,0]>300)&(dims[:,0]<335)&(dims[:,1]>28)&(dims[:,1]<42)
print(ok.sum(), np.percentile(dims[ok,0],[1,50,99]),np.percentile(dims[ok,1],[1,50,99]))
print(len(odd))
for o in odd: print(o)
