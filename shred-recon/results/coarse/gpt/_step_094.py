open('clean.py','w').write('''from quality import *
from render import render
# snap only well-supported flat colors, verifying with forward map
palettes=[[[255,255,255],[51,51,51]], [[255,255,255],[121,78,31],[245,238,232],[204,204,204],[0,0,0],[85,85,85],[136,136,136],[51,51,51]],[[238,248,255],[231,213,200],[61,39,192],[106,41,26],[159,159,231]],pal]
# prepare updated angles
'''+open('refine.py').read().split('def precise')[0].split('rec=')[0]+'''\n'''+ 'def precise'+open('refine.py').read().split('def precise')[1].split('for i,z')[0]+'''
for i,z in pickle.load(open('log','rb')).items():
 if z[2]<17:continue
 p,t,h=fixed[i];tnew,dt=precise(p,t,h);fixed[i]=p,tnew,h

def refine(n,r,x,i):
 im=rec[abs(i)];h=len(im)
 if n==0 and r<4:return im
 A,b=matobs(abs(i));z=im.reshape(-1,3).astype('float32');height=np.arange(h)[:,None];width=np.arange(96)[None,:]
 a=np.array(palettes[n]);d,k=KD(a).query(z);s=a[k].astype('float32')
 def support(j):
  return c.dilate(((k==j)&(d<9)).astype('uint8').reshape(h,96),np.ones((7,7),'uint8')).ravel()>0
 # nearest locally verified ink color
 bad=np.zeros(len(d),bool);idx=np.where(d>9)[0]
 if len(idx):
  q=np.stack([support(j)[idx] for j in range(len(a))],axis=1)
  dk=np.sum((z[idx,None,:]-a)**2,axis=2)+1.e6*(~q)
  s[idx]=a[dk.argmin(axis=1)]
 # forward rendering agreement test
 err=abs(np.clip(A@s,0,255)-b).max(1)
 mask=(abs(A.T)@(err>3.2).astype('float32'))>.04
 s[mask]=z[mask]
 delta=(s-z);m=np.max(abs(delta),axis=1)
 err2=abs(np.clip(A@s,0,255)-b).max(1)
 mask|=(abs(A.T)@(err2>4.0).astype('float32'))>.02
 s[mask]=z[mask]
 if n==3:print(i,'orig',round(abs(z-a[k]).sum()/len(k),3),'snap',round(abs(s-z).sum()/len(k),3),'revert',np.sum(mask),round(err.max(),1),round(err2.max(),1)) if i in [5,19,166,12,172,104,-27] else None
 return np.uint8(s.reshape(im.shape))
if __name__=='__main__':
 import concurrent.futures as cf
 with cf.ThreadPoolExecutor(4) as pool:
  futures={abs(i):pool.submit(refine,n,y,x,i) for n,pg in enumerate(pages) for y,row in enumerate(pg) for x,i in enumerate(row) if i}
  improved={i:f.result() for i,f in futures.items()};render(improved,'better')
''');exec(open('clean.py').read())