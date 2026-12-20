
import numpy as np, pickle, cv2
OP=np.load('OP.npy'); N=OP.shape[0]
CH=np.load('CH.npy')
feat=np.load('feat.npy'); iscream=feat[:,1]>0.3
ph=pickle.load(open('ph.pkl','rb'))
short=(OP[:,0,312:].reshape(N,-1).max(1)==0)
nl=[i for i in np.where(iscream)[0] if i not in ph and not short[i]]
G=OP.astype(int)
nodes=[]
for i in nl:
    p=G[i,0]; ink=((p[...,2]<150)&(p[...,0]>p[...,2])).sum(1)  # navy ink: r low
    top=ink[:160].sum(); bot=ink[160:].sum()
    if top+bot>15: nodes.append((i,0 if bot>=top else 1,top+bot))
print(len(nodes))
nd=[(i,o) for i,o,_ in nodes]
idx=[i*2+o for i,o in nd]; n=len(idx)
C=CH[np.ix_(idx,idx)].copy(); np.fill_diagonal(C,1e9)
order=np.dstack(np.unravel_index(np.argsort(C,axis=None),C.shape))[0]
nxt=[-1]*n;prv=[-1]*n;comp=list(range(n));cnt=0
for a,b in order:
    if nxt[a]!=-1 or prv[b]!=-1 or comp[a]==comp[b]: continue
    nxt[a]=b;prv[b]=a;ca,cb=comp[a],comp[b];comp=[ca if x==cb else x for x in comp];cnt+=1
    if cnt==n-1: break
s=[k for k in range(n) if prv[k]==-1][0];out=[]
while s!=-1: out.append(nd[s]);s=nxt[s]
pickle.dump(out,open('row0ink.pkl','wb'))
img=np.full((140,n*32,3),200,np.uint8)
for k,(i,o) in enumerate(out): img[:,k*32:(k+1)*32]=OP[i,o,180:]
cv2.imwrite('row0.png',cv2.resize(img,None,fx=2,fy=2))
full=cv2.imread('let2.png')
cv2.imwrite('sig.png',full[1280:1920,:])
