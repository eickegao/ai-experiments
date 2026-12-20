open('refine.py','w').write('''from invert import *
from render import render
rec=pickle.load(open('rec','rb'));log=pickle.load(open('log','rb'))
def precise(p,t,h):
 q,r=near(p,t,h,2);x,y=q.T;d=np.array([48,h/2]);xy=np.array([[0,0],[0,1],[1,0]]);col=a[y[:,None]+xy[:,1],x[:,None]+xy[:,0]].astype(float)
 g=np.log1p(((col[:,1:]-col[:,0:1])**2).sum(2)/80)
 # predict membership at limiting angles
 pts=(q[:,None,:]+xy-p)@rot(t);x=pts[:,:,0];y=pts[:,:,1]
 def mask(dt):
  return (abs(x*np.cos(dt)+y*np.sin(dt))<48)&(abs(y*np.cos(dt)-x*np.sin(dt))<h/2)
 lo,hi=-.0009,.0009;aa=mask(lo);bb=mask(hi);change=aa!=bb;left=np.full(x.shape,lo);right=-left
 for _ in range(20):
  z=(left+right)/2;update=mask(z)==aa;left[update]=z[update];right[~update]=z[~update]
 steps=np.unique((left[change]+right[change])/2);steps=np.r_[lo,steps,hi];diff=np.diff(steps);values=(steps[1:]+steps[:-1])/2
 def score(v):
  b=mask(v);return g[b[:,0:1]!=b[:,1:]].sum()
 scores=np.array([score(z) for z in values]);k=scores.argmax();return t+values[k],diff[k]
for i,z in log.items():
 if z[2]<17:continue
 p,t,h=fixed[i];tnew,dt=precise(p,t,h);fixed[i]=p,tnew,h
 f,d,uv=solve(i,it=18);print(i,round((tnew-t)*1.e6,2),round(dt*1.e6,2),abs(d).mean(1).max());rec[i]=np.uint8(f.round())
pickle.dump(rec,open('new','wb'));render(rec,'page')
''');exec(open('refine.py').read())