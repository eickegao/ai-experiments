
import numpy as np, pickle, cv2, time
t0=time.time()
import asm
from asm import *
ptype=np.load('ptype.npy')
CH=np.load('CH.npy'); infH=np.load('infH.npy')
nonw=(OP[:,:,:,2:30].min(-1)<225).any(-1).astype(np.float32)  # N,2,320
P=nonw.reshape(2*N,320)
inter=P@P.T; sz=P.sum(1)
mn=np.minimum(sz[:,None],sz[None,:])
ov=np.where(mn>3,inter/np.maximum(mn,1),0.5)
C2=CH+30*(1-ov)
np.save('C2.npy',C2.astype(np.float32))
nc=~np.repeat(iscream,2)
E1=[];E2=[]
b1=C2.argmin(1);b0=C2.argmin(0)
for a in np.where(nc)[0]:
    b=b1[a]
    if infH[a,b]<=6: continue
    if b0[b]==a: E1.append((C2[a,b],a,b))
    else:
        row=np.partition(C2[a],1)[:2]
        E2.append((C2[a,b],C2[a,b]/(row[1]+1e-6),a,b))
for b in np.where(nc)[0]:
    a=b0[b]
    if b1[a]==b or infH[a,b]<=6: continue
    col=np.partition(C2[:,b],1)[:2]
    E2.append((C2[a,b],C2[a,b]/(col[1]+1e-6),a,b))
E1.sort();E2.sort()
nm=0
for c,a,b in E1:
    if c>30: break
    nm+=try_merge(a//2,a%2,b//2,b%2,0,1)
n1=nm
for c,r,a,b in E2:
    if c>18: break
    if r>0.85: continue
    nm+=try_merge(a//2,a%2,b//2,b%2,0,1)
print(n1,nm,time.time()-t0)
import collections
ct={}
for cid,ms in cl.items():
    cnt=collections.Counter(ptype[m] for m in ms if ptype[m] not in 'B')
    ct[cid]=cnt.most_common(1)[0][0] if cnt else 'B'
pickle.dump((pos,cl,ct),open('hclusters.pkl','wb'))
for t in 'IDP':
    cs=sorted([c for c in cl if ct[c]==t],key=lambda k:-len(cl[k]))
    print(t,[len(cl[c]) for c in cs][:40])
cs=sorted([c for c in cl if ct[c]=='I' and len(cl[c])>=3],key=lambda k:-len(cl[k]))
info=sheet(cs,'inv.png',3000,3200); print(len(cs),len(info))
