
import numpy as np, pickle, cv2
from solver import CH
OP=np.load('OP.npy'); N=OP.shape[0]
_,gr=pickle.load(open('sig_greet.pkl','rb'))
ix=[i*2+o for i,o in gr]
C=CH[np.ix_(ix,ix)]
np.set_printoptions(linewidth=250,precision=0,suppress=True)
print(C)
# any other cream no-line pieces with small ink near bottom that were excluded?
feat=np.load('feat.npy'); iscream=feat[:,1]>0.3
ph=pickle.load(open('ph.pkl','rb'))
short=(OP[:,0,312:].reshape(N,-1).max(1)==0)
G=OP.astype(int)
ex=[]
for i in np.where(iscream)[0]:
    if i in ph or short[i] or i in [g[0] for g in gr]: continue
    for o in (0,1):
        p=G[i,o]; ink=((p[...,2]<150)&(p[...,0]>p[...,2]))
        if ink[200:].sum()>0 and ink[:160].sum()==0: ex.append((i,o,int(ink.sum())))
print(ex)
tiles=[]
for (i,o,_) in ex[:20]:
    t=np.full((170,40,3),90,np.uint8); t[:,4:36]=OP[i,o,150:]; tiles.append(t)
if tiles: cv2.imwrite('greet2.png',cv2.resize(np.hstack(tiles),None,fx=3,fy=3,interpolation=cv2.INTER_CUBIC))
