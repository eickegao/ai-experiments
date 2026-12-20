from common import *;img=np.load('inverted.npy',mmap_mode='r');
for x in [0,1,2,3]:
 p=img[x];inds=np.where(((p.max(2)-p.min(2))>20)&(p.min(2)>125));print(len(inds[0]));
for k,x1,x2 in [(1,180,250),(2,0,1728)]:
 p=img[k];d=p[:,x1:x2];print('cond')
 for y1,y2 in [(0,316),(270,320),(320,1588),(1920,2200)]:
  p1=d[y1:y2].reshape(-1,3);c=np.bincount(p1[:,0]);print(y1,c.argsort()[-8:])
