from common import *;p=np.load('inverted.npy',mmap_mode='r')[0];ind=np.load('index.npy')[0];
for j in range(5):
 a=p[(j+1)*320-1].reshape(54,32,3)[7:47].astype(float);b=p[(j+1)*320].reshape(54,32,3)[7:47].astype(float);
 c=np.log(1+((a[:,None]-b[None,:])/6)**2).mean((2,3));print(j,np.diag(c).round(1));print([(k+7,int(ind[j,k+7]),int(l+7)) for k,l in enumerate(c.argmin(1)) if k!=l and c[k,k]>.8*c[k,l]+.4])
print(ind[:6,7:47]);