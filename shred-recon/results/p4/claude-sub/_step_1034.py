
import numpy as np, pickle, cv2
import asm
from asm import *
ptype=np.load('ptype.npy')
CH=np.load('CH.npy');CV=np.load('CV.npy');infV=np.load('infV.npy')
S=[i for i in range(N) if ptype[i]=='P']
idx=np.array([i*2+o for i in S for o in (0,1)])
h=CH[np.ix_(idx,idx)]; v=CV[np.ix_(idx,idx)]; iv=infV[np.ix_(idx,idx)]
E=[]
aa,bb=np.where(h<30)
for a,b in zip(aa,bb): E.append((h[a,b],'H',idx[a],idx[b]))
aa,bb=np.where((v<25)&(iv>8))
for a,b in zip(aa,bb): E.append((v[a,b]*1.5,'V',idx[a],idx[b]))
E.sort(key=lambda e:e[0])
nm=0
for cost,typ,a,b in E:
    nm+=try_merge(a//2,a%2,b//2,b%2,*((0,1) if typ=='H' else (1,0)))
cs=sorted([c for c in cl if len(cl[c])>1],key=lambda k:-len(cl[k]))
print(nm,[len(cl[c]) for c in cs])
pickle.dump({c:[(m,)+pos[m][1:] for m in cl[c]] for c in cs},open('photo_cl.pkl','wb'))
info=sheet(cs[:12],'photo.png',4000,2400); print(info)
for c in cs[:4]:
    ms=cl[c]; print(c,min(pos[m][1] for m in ms),max(pos[m][1] for m in ms),min(pos[m][2] for m in ms),max(pos[m][2] for m in ms), sum(short[m] for m in ms))
