open('phmatch.py','w').write('''from common import *
from scipy.optimize import linear_sum_assignment as lsa
p=np.load('inverted.npy',mmap_mode='r')[0]
a=p[1917:1920,224:1504].astype(float).reshape(3,40,32,3).transpose(1,0,2,3);b=p[1920:1928,224:1504].astype(float).reshape(8,40,32,3).transpose(1,0,2,3)
v1=a[:,-1];v2=b[:,0];v0=a[:,-2];v3=b[:,1];
def loss(x):return np.log(1+(x/6)**2).mean((-2,-1))
cost=loss(v1[:,None]-v2[None,:])*.5+.25*loss((1.6*v1-.6*v0)[:,None]-v2[None,:])+.25*loss(v1[:,None]-(1.6*v2-.6*v3)[None,:]);
x=22;ii,jj=lsa(cost[x:,x:]);z=np.r_[np.arange(x),x+jj];print(z);print(np.diag(cost[:22,:22]).round(2));print([(k,round(float(cost[k,k]),2),round(float(cost[k,j]),2)) for k,j in enumerate(z) if k!=j]);
new=p[1880:1930,224:1504].copy();new[40:48]=np.hstack(b[z]);cv2.imwrite('edgen.png',cv2.resize(new,(1280,300),interpolation=cv2.INTER_NEAREST))
''');exec(open('phmatch.py').read())