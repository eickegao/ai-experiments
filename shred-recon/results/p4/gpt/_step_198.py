import cv2,numpy as np,shutil
for j in range(1,5):shutil.copyfile(f'clean{j}.png',f'page{j}.png')
a=cv2.imread('page4.png').astype(float);ind=np.load('index.npy')[3];
for j in range(7):
 p=a[j*320:(j+1)*320];n=np.diff(p,axis=1);x=(np.max(abs(n),axis=-1)>125).sum(0);print(j,[(k+1,int(x[k*32+31]),int(ind[j,k]),int(ind[j,k+1])) for k in range(53) if x[k*32+31]>=10]);
for y in range(320,2230,320):
 p=np.max(abs(a[y]-a[y-1]),axis=1);ix=np.where(p>125)[0];print(y,[int(i[0]) for i in np.split(ix,np.where(np.diff(ix)>1)[0]+1) if len(i)>5]);
print((a[1280:1600].min(2)<210).sum(0)[::32])