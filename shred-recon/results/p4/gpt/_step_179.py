from common import *
imgs=np.load('inverted.npy');from collections import Counter
for m in [1,2,3]:
 p=imgs[m];s=p[:,:,:].reshape(-1,3).astype(np.int32);v,q=np.unique(s[:,0]+256*s[:,1]+65536*s[:,2],return_counts=True);print([([int(v[i]//a%256) for a in [1,256,65536]],int(q[i])) for i in q.argsort()[-25:][::-1]])
for j in [1,2,3]:
 p=imgs[j];a=np.median(p[:,252:1484],axis=1);print(j,[(i,list(map(int,a[i]))) for i in range(len(a)) if (i==0 or not np.all(a[i]==a[i-1]))][:50])