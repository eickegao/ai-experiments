open('chain.py','w').write('''from common import *
def rev(a):return [-i for i in a[::-1]]
def join(labels,D,flip=True,cut=0,lim=1e9,log=False):
 # pre-symmetric D, both signs
 L=list(labels);Z={i:j for j,i in enumerate(L)};idx=np.array([Z[-i] if flip else Z[i] for i in L]);
 M=D.copy();M[np.abs(labels)[:,None]==np.abs(labels)]=1e7
 chains={i:[i] for i in L};history=[]
 while len(chains)>1:
  # choose pairs
  starts=list(chains);ends=[chains[i][-1] for i in starts];b=M[np.ix_([Z[i] for i in ends],[Z[i] for i in starts])];b[np.eye(len(b),dtype=bool)]=1e7
  if flip:b[np.array(ends)[:,None]==-np.array(starts)]=1e7
  best=b.argmin(1);r=np.arange(len(b));delta=np.partition(b,1,axis=1)[:,1]-b[r,best];delta2=np.partition(b,1,axis=0)[1,best]-b[r,best];
  score=np.minimum(delta,delta2);score[(b[r,best]>b.min(0)[best])|(b[r,best]>lim)]=-1
  j=score.argmax();k=best[j];
  if score[j]<cut or b[j,k]>=1e6:break
  a,c=starts[j],starts[k];new=chains[a]+chains[c];history.append((ends[j],c,b[j,k],score[j]));
  if flip:del chains[-chains[a][-1]];del chains[-chains[c][-1]]
  del chains[c];chains[a]=new
  if flip:chains[-new[-1]]=rev(new)
 out=sorted([v for k,v in chains.items() if not flip or k>-v[-1]],key=len,reverse=True)
 if log:print(history[-10:]);
 return out,history
def stack(rows,name='r',width=54,scale=.65):
 a=np.full((len(rows)*328,width*32,3),160,np.uint8)
 for j,r in enumerate(rows):
  if len(r):
   p=row(r[:width]);a[j*328:j*328+len(p),:p.shape[1]]=p
 cv2.imwrite(name+'.png',cv2.resize(a,None,fx=scale,fy=scale,interpolation=cv2.INTER_AREA))
''');s=open('photo.py').read().split('for i')[0];open('photo.py','w').write(s+'''from chain import *
F=np.r_[f,-f];p=np.array([get(i) for i in F]).astype('f');le=p[:,:,0];ri=p[:,:,-1];
# robust
D=np.array([np.log1p(((le-v)**2)/16).mean((1,2)) for v in ri]);
np.save('phD.npy',D)
rr,hh=join(F,D,cut=.08,lim=2.8);print(rr);stack(rr[:12],'pr',42,.42)
''');exec(open('photo.py').read())