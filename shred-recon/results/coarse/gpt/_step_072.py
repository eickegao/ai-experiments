open('fit.py','w').write('''import numpy as np,cv2 as c,pickle
meta=pickle.load(open('meta','rb'));a=c.imread('tray.png')
def rot(t):
 return np.array([[np.sin(t),np.cos(t)],[-np.cos(t),np.sin(t)]])
def filt(z,r):
 dx,dy=r.T
 return (abs(z[:,0])<dx)&(abs(z[:,1])<dy)
def near(p,t,h,sz=4):
 R=rot(t);d=np.array([48,h/2]);box=np.ceil(abs(R)@(d+sz+1)).astype(int)
 # construct boundary point pairs via lattice
 l=[]
 for j in (0,1):
  y,x=np.mgrid[-d[1-j]-1:d[1-j]+2,-sz:sz+1]
  for s in (-1,1):
   w=np.stack([x+d[j]*s,y],2).reshape(-1,2)
   l.append(w[:,::1-2*j]@R.T)
 xy=np.rint(np.vstack(l)+p).astype(int);ix=np.unique(xy[:,0]+8000*xy[:,1]);x,y=ix%8000,ix//8000
 q=np.column_stack([x,y]);r=(q-p)@R;dist=np.max(abs(r)-d,axis=1);on=abs(dist)<=sz
 q=q[on];r=r[on];x,y=q.T
 return q,r

def fit(p,t,h,wide=0):
 d=np.array([48,h/2]);R=rot(t);q,r=near(p,t,h,3+wide);x,y=q.T
 xy=np.array([[0,0],[0,1],[1,0]]);col=a[y[:,None]+xy[:,1],x[:,None]+xy[:,0]].astype(float)
 g=np.log1p(((col[:,1:]-col[:,0:1])**2).sum(2)/80)
 # linearized offset per sample
 pts=(q[:,None,:]+xy-p)@R;ax=np.argmax(abs(r)-d,axis=1)
 edge=np.take_along_axis(pts,ax[:,None,None],axis=2)[:,:,0];v=np.sign(edge[:,0]);edge=edge*v[:,None]-d[ax,None]
 angle=(r[:,1]*(ax==0)-r[:,0]*(ax==1))*v
 def get(dp,dt):
  k=dt*angle-v*dp[ax];inside=edge+k[:,None]<0;return (g*(inside[:,1:]!=inside[:,0:1])).sum(0).sum()
 scores=[]
 for offx in range(-wide,wide+1):
  for offy in range(-wide,wide+1):
   dp=np.array([offx,offy])@R
   # find all breakpoints in close angle range
   l=0.008 if wide else 0.002
   shift=edge-v[:,None]*dp[ax,None];den=angle+(abs(angle)<1e-8)*1e-8
   z=-shift/den[:,None];lo=np.minimum(z[:,0:1],z[:,1:]);hi=np.maximum(z[:,0:1],z[:,1:]);
   mask=(lo<l)&(hi>-l);z=np.r_[-l,lo[mask],hi[mask],l];order=z.argsort();tot=np.r_[0,g[mask],-g[mask],0][order].cumsum();z=z[order];tot[(z<-l)|(z>=l)]=-1;k=tot.argmax();dt=(z[k]+z[k+1])/2;scores.append((tot[k],offx,offy,dt))
 _,dx,dy,dt=max(scores);p=p+[dx,dy];t=t+dt
 # quality per side
 r=(q[:,None,:]+xy-p)@rot(t);inside=(abs(r)<d).all(2);groups=np.argmax(abs(r[:,0])-d,axis=1)*2+(np.take_along_axis(r[:,0],np.argmax(abs(r[:,0])-d,axis=1)[:,None],1)[:,0]>0)
 edge=(inside[:,1:]!=inside[:,0:1]);sc=np.array([(g[edge&(groups[:,None]==k)]).mean() for k in range(4)])
 return (p,t,h),sc
if __name__=='__main__':
 fixed={}
 for i,(p,t,h) in meta.items():
  (p2,t2,h),sc=fit(p,t,h)
  if min(sc)<1.8 or abs(t2-t)>.0005 or i>=349:
   (p2,t2,h),sc=fit(p,t,h,2)
   print(i,p2-p,round((t2-t)*10000,2),sc.round(2))
  fixed[i]=p2,t2,h
 pickle.dump(fixed,open('fixed','wb'))
''');exec(open('fit.py').read())