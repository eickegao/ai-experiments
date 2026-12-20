
import numpy as np, cv2
im=cv2.imread('tray.png')
hsv=cv2.cvtColor(im,cv2.COLOR_BGR2HSV)
bg=((hsv[...,0]>=8)&(hsv[...,0]<=22)&(hsv[...,1]>90)&(hsv[...,1]<190)&(hsv[...,2]>120))
# per-row median of bg pixels
rowmed=np.zeros((im.shape[0],3),np.float32)
for y in range(im.shape[0]):
    r=im[y][bg[y]]
    rowmed[y]=np.median(r,axis=0)
d=np.abs(im.astype(np.float32)-rowmed[:,None,:]).max(axis=2)
np.save('d.npy',d.astype(np.uint8))
print(np.percentile(d[bg][::50],[50,90,99,99.9]))
# column variation?
colmed=np.array([np.median(d[:,x][bg[:,x]]) for x in range(0,im.shape[1],500)])
print(colmed)
for t in (12,18,25):
    m=(d>t).astype(np.uint8)
    m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
    n,lab,st,cen=cv2.connectedComponentsWithStats(m)
    a=st[1:,4]
    print(t,n-1,((a>7000)&(a<12500)).sum(), ((a<7000)&(a>300)).sum(), (a>12500).sum())
    cv2.imwrite(f'mask{t}.png',m[1000:2200,1000:2200]*255)
