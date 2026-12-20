open('refine.py','w').write('''from warp import *
import scipy.sparse as sp,time
adj=np.load('ds.npy');phids=np.load('phids.npy')
def reconstruct(i,iters=13,verbose=False):
 u,v,im,n=coord(i);t,err,_=adj[abs(i)-1];
 U=u*np.cos(t)+v*np.sin(t);V=-u*np.sin(t)+v*np.cos(t)
 keep=(abs(U)<15.99998)&(abs(V)<n/2-.0001)
 b=im[keep].astype('f');m=len(b)
 def axis(x,l):
  xx=x+(l-1)/2;k=np.floor(xx).astype('i');s=(xx-k).astype('f');r=1-s;
  return np.clip(k[:,None]+np.arange(-1,3,dtype='i'),0,l-1),np.stack([-s*r*r,1-s*s*(2-s),1-r*r*(2-r),-r*s*s],axis=1)
 X,d=axis(U[keep],32);Y,e=axis(V[keep],n);col=(Y[:,:,None]*32+X[:,None,:]).ravel();dat=(d[:,None,:]*e[:,:,None]).ravel()
 A=sp.csr_matrix((dat,col,np.arange(0,16*m+1,16,dtype='i')),shape=(m,32*n));AT=A.T.tocsr()
 x0=get(i).reshape(-1,3).astype('f');x=x0.copy()
 if abs(i) in phids and n==320:
  reg=.024
 else:reg=.003
 # clip observations
 for it in range(iters):
  pred=A@x
  res=b-np.clip(pred-.43,0,255)
  if verbose and it in [0,1,2,3,4,6,10,15,19,29,iters-1]:print(it,np.round([np.abs(res).mean(),np.std(res),np.max(abs(res)),np.mean(np.abs(x-x0))],3))
  x=np.clip(x+.51*(AT@res+reg*(x0-x)),0,255)
 return x.reshape(n,32,3)
if __name__=='__main__':
 ids0=[-301,-218,776,418,1241,936,1493,-436,-1137,383,1383,-808,1003,-1071,413,972,-669,483,-588,-438,-1376,-398,-1408,1179,-386,105,610,35,21,75,76,109,22,130,1450]
 t=time.time();a=[];b=[]
 for i in ids0:
  if N[abs(i)-1]<320:continue
  a.append(get(i));b.append(reconstruct(i,18,i in [972,-301,109,21,130]).round().astype('uint8'))
 print(time.time()-t);cv2.imwrite('compare.png',np.vstack([np.hstack(t) for t in [a,b]]))
''');exec(open('refine.py').read())