
import numpy as np, cv2, pickle, time
from scipy.ndimage import gaussian_filter1d
t0=time.time()
OP=np.load('OP.npy'); N=OP.shape[0]
short=(OP[:,0,312:].reshape(N,-1).max(1)==0)
F=OP.astype(np.float32)
Lc=gaussian_filter1d(F[:,:,:,0]*0.7+F[:,:,:,1]*0.3,1.0,axis=2)
Rc=gaussian_filter1d(F[:,:,:,31]*0.7+F[:,:,:,30]*0.3,1.0,axis=2)
Lc[short,:,310:]=0;Rc[short,:,310:]=0
def info(X): return X.std(axis=2).max(axis=2)
iL,iR=info(Lc[:,:,:310]),info(Rc[:,:,:310])
A=Rc.reshape(2*N,-1);B=Lc.reshape(2*N,-1)
CH=np.zeros((2*N,2*N),np.float32)
for s in range(0,2*N,100):
    CH[s:s+100]=np.abs(A[s:s+100,None,:]-B[None,:,:]).mean(2)
sh2=np.repeat(short,2)
CH[sh2[:,None]!=sh2[None,:]]=1e9
idx=np.arange(2*N)
CH[idx,idx]=1e9; CH[idx,idx^1]=1e9
np.save('CH.npy',CH)
CV=np.load('CV.npy');infV=np.load('infV.npy')
infH=np.maximum(iR.reshape(-1)[:,None],iL.reshape(-1)[None,:])
np.save('infH.npy',infH)
edges=[];edges2=[]
for C,inf,typ,thr in ((CH,infH,'H',6),(CV,infV,'V',10)):
    b1=C.argmin(1); b0=C.argmin(0)
    for a in range(2*N):
        b=b1[a]
        row=np.partition(C[a],1)[:2]; col=np.partition(C[:,b],1)[:2]
        if inf[a,b]<=thr: continue
        if b0[b]==a:
            ratio=C[a,b]/(min(row[1],col[1])+1e-6)
            edges.append((C[a,b]*(1 if typ=='H' else 2),ratio,typ,a,b))
        elif typ=='H':
            edges2.append((C[a,b],C[a,b]/(row[1]+1e-6),typ,a,b))
    if typ=='H':
        for b in range(2*N):
            a=b0[b]
            if b1[a]==b or inf[a,b]<=thr: continue
            col=np.partition(C[:,b],1)[:2]
            edges2.append((C[a,b],C[a,b]/(col[1]+1e-6),typ,a,b))
edges.sort();edges2.sort()
print(len(edges),len(edges2),time.time()-t0)
pickle.dump((edges,edges2),open('edges.pkl','wb'))
# piece features
hsv=np.stack([cv2.cvtColor(OP[i,0],cv2.COLOR_BGR2HSV) for i in range(N)])
b,g,r=[OP[:,0,...,k].astype(int) for k in range(3)]
valid=np.ones((N,320,32),bool); valid[short,312:]=False
cnt=valid.sum((1,2))
white=(r>240)&(g>240)&(b>240)&valid
cream=(r>240)&(g>232)&(b>215)&(b<242)&(r-b>10)&valid
navy=(b>r+40)&(r<80)&valid
sat=(hsv[...,1]>110)&(hsv[...,2]>140)&~navy&valid
dark=(hsv[...,2]<110)&(hsv[...,1]<90)&valid
feat=np.stack([x.sum((1,2))/cnt for x in (white,cream,navy,sat,dark)],1)
other=1-(white|cream|navy).sum((1,2))/cnt
np.save('feat.npy',np.column_stack([feat,other]))
print(np.round(np.percentile(feat,[10,50,90],axis=0),2))
print((feat[:,1]>0.3).sum(), (other>0.5).sum(), ((feat[:,0]>0.995)).sum())
