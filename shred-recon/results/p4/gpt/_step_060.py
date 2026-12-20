from tryl import *
for j in [1,4,5]:
 for k,i in enumerate(flats[j]):
  p=get(i);idx=np.where(p[:,:,2]<140);print(j,k,i,*[f'{v.min()}-{v.max()}' if len(v) else '-' for v in [idx[0][(idx[0]>=a)&(idx[0]<a+80)] for a in range(0,320,80)]],p[0,:,2].min(),p[-1,:,2].min())
cv2.imwrite('zoom.png',cv2.resize(row([flats[1][i] for i in [0,1,2,3,4,5,6,31,32]]),None,fx=3,fy=3))