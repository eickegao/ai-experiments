
import numpy as np, cv2, pickle, time
from scipy.ndimage import gaussian_filter1d
t0=time.time()
pieces,meta=pickle.load(open('pieces.pkl','rb'))
N=len(pieces)
short=np.array([p.shape[0]==312 for p in pieces])
def orient(i,o):
    p=pieces[i]
    if o: p=p[::-1,::-1]
    if p.shape[0]<320: p=np.vstack([p,np.zeros((320-p.shape[0],32,3),np.uint8)])
    return p
OP=np.zeros((N,2,320,32,3),np.uint8)
for i in range(N):
    for o in range(2): OP[i,o]=orient(i,o)
np.save('OP.npy',OP)
F=OP.astype(np.float32)
Lc=gaussian_filter1d(F[:,:,:,1:3].mean(3),1.5,axis=2)   # N,2,320,3
Rc=gaussian_filter1d(F[:,:,:,29:31].mean(3),1.5,axis=2)
Lc[short,:,308:]=0;Rc[short,:,308:]=0
Tc=F[:,:,1:3].mean(2)  # N,2,32,3
Bc=np.zeros_like(Tc)
for i in range(N):
    h=312 if short[i] else 320
    Bc[i]=F[i,:,h-3:h-1].mean(1)
def info(X): return X.std(axis=2).max(axis=2)  # N,2
iL,iR,iT,iB=info(Lc[:,:,:308]),info(Rc[:,:,:308]),info(Tc),info(Bc)
A=Rc.reshape(2*N,-1);B=Lc.reshape(2*N,-1)
CH=np.zeros((2*N,2*N),np.float32)
for s in range(0,2*N,100):
    CH[s:s+100]=np.abs(A[s:s+100,None,:]-B[None,:,:]).mean(2)
sh2=np.repeat(short,2)
CH[sh2[:,None]!=sh2[None,:]]=1e9
idx=np.arange(2*N)
CH[idx,idx]=1e9; CH[idx,idx^1]=1e9
# index mapping: flat = i*2+o
A2=Bc.reshape(2*N,-1);B2=Tc.reshape(2*N,-1)
CV=np.abs(A2[:,None,:]-B2[None,:,:]).mean(2)
CV[sh2,:]=1e9  # short pieces (bottom row) have nothing below
CV[idx,idx]=1e9; CV[idx,idx^1]=1e9
np.save('CH.npy',CH);np.save('CV.npy',CV)
infH=np.maximum(iR.reshape(-1)[:,None],iL.reshape(-1)[None,:])
infV=np.maximum(iB.reshape(-1)[:,None],iT.reshape(-1)[None,:])
print(time.time()-t0)
edges=[]
for C,inf,typ,thr in ((CH,infH,'H',6),(CV,infV,'V',8)):
    b1=C.argmin(1); b0=C.argmin(0)
    for a in range(2*N):
        b=b1[a]
        if b0[b]==a and inf[a,b]>thr:
            row=np.partition(C[a],1)[:2]; col=np.partition(C[:,b],1)[:2]
            ratio=C[a,b]/(min(row[1],col[1])+1e-6)
            edges.append((C[a,b]*(1 if typ=='H' else 3),ratio,typ,a,b))
edges.sort()
print(len(edges), [round(e[0],1) for e in edges[::200]])
pickle.dump(edges,open('edges.pkl','wb'))
