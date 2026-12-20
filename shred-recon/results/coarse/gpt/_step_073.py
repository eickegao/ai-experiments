open('invert.py','w').write('''from fit import *
from scipy.sparse import csr_matrix
fixed=pickle.load(open('fixed','rb'))
def kernel(x,n,k):
 z=x%1;j=np.floor(x).astype(np.int32)[:,None]+np.arange(-1,3,dtype=np.int32)
 t=1-z
 w=np.stack([-k*z*t*t,t*t*(1+2*z)+k*t*z*z,z*z*(1+2*t)+k*z*t*t,-k*t*z*z],axis=1)
 return np.clip(j,0,n-1),w

def observations(i):
 p,t,h=fixed[i];R=rot(t);d=np.array([48,h/2]);x,y=np.ceil(np.abs(R)@d).astype(int)
 yy,xx=np.mgrid[-y:y,-x:x]+.5;xy=np.stack([xx,yy],axis=-1).reshape(-1,2);uv=xy@R
 valid=(abs(uv)<d).all(axis=1);x,y=(xy[valid]+p).astype(int).T
 return uv[valid]+d-.5,a[y,x].astype(np.float32),h

def solve(i,k=1,it=12):
 uv,b,h=observations(i);x,y=uv.T
 jx,wx=kernel(x,96,k);jy,wy=kernel(y,h,k)
 j=(jy[:,:,None]*96+jx[:,None,:]).reshape(-1);w=(wy[:,:,None]*wx[:,None,:]).reshape(-1)
 A=csr_matrix((w.astype('float32'),j,np.arange(0,len(j)+1,16,dtype=np.int32)),shape=(len(x),96*h));B=A.T.tocsr()
 s=B@np.ones((len(x),1),np.float32);f=B@b/np.maximum(s,.4);f=np.clip(f,0,255)
 for _ in range(it):
  diff=b-A@f;diff[(b==255)&(diff<0)]=0;diff[(b==0)&(diff>0)]=0
  f+=.59*(B@diff);np.clip(f,0,255,out=f)
 return f.reshape(h,96,3),diff,uv
if __name__=='__main__':
 for i in [5,14,1,10,271,357,61]:
  imgs=[]
  for k in [0,.5,.75,1]:
   f,d,uv=solve(i,k,15);imgs.append(f);mask=(np.abs(d)>3).any(1)
   print(i,k,np.round([np.mean(abs(d)),mask.sum(),np.std(d),np.std(f-c.GaussianBlur(f,(3,3),.65)),np.sum(f.mean(2)<251)],3))
  c.imwrite('inv%d.png'%i,np.uint8(np.hstack(imgs).round()))
''');exec(open('invert.py').read())