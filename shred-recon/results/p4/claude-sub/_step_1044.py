
import numpy as np, pickle, cv2, time
from scipy.ndimage import binary_dilation
t0=time.time()
OP=np.load('OP.npy'); N=OP.shape[0]
short=(OP[:,0,312:].reshape(N,-1).max(1)==0)
feat=np.load('feat.npy'); iscream=feat[:,1]>0.3
ptype=np.load('ptype.npy')
CH=np.load('CH.npy')
cand=np.array([i for i in range(N) if ptype[i] in 'IB' ])
# profile: text-ish dark or shading rows
mn=OP[:,:,:,2:30].min(-1)  # N,2,320,28
prof=((mn<200).sum(-1)>=1)   # N,2,320
P=prof[cand].reshape(len(cand)*2,320)
Pd=np.stack([binary_dilation(p,iterations=2) for p in P])
A=P.astype(np.float32);B=Pd.astype(np.float32)
inter=np.minimum(A@B.T,(A@B.T).T)
sz=A.sum(1)
union=sz[:,None]+sz[None,:]-inter
iou=inter/np.maximum(union,1)
ok=(sz>=12)
iou[~ok,:]=0;iou[:,~ok]=0
sh2=np.repeat(short[cand],2)
iou[sh2[:,None]!=sh2[None,:]]=0
n2=len(cand)*2
idx=np.arange(n2); iou[idx,idx]=0; iou[idx,idx^1]=0
grp=np.arange(len(cand)); flip=np.zeros(len(cand),int)
members={k:[k] for k in range(len(cand))}
aa,bb=np.where(iou>0.7)
order=np.argsort(-iou[aa,bb])
for k in order:
    a,b=aa[k],bb[k]; pa,oa,pb,ob=a//2,a%2,b//2,b%2
    ga,gb=grp[pa],grp[pb]
    if ga==gb: continue
    if len(members[ga])+len(members[gb])>54: continue
    if (flip[pa]^oa)!=(flip[pb]^ob):
        for m in members[gb]: flip[m]^=1
    for m in members[gb]: grp[m]=ga
    members[ga]+=members[gb]; del members[gb]
gs=sorted(members.values(),key=len,reverse=True)
print([len(g) for g in gs[:30]], sum(ok)//2, time.time()-t0)
def chain(nodes):
    ix=[i*2+o for i,o in nodes]; n=len(ix)
    C=np.zeros((n+1,n+1),np.float32); C[:n,:n]=np.minimum(CH[np.ix_(ix,ix)],80); np.fill_diagonal(C,1e6)
    seq=list(range(n))+[n]; m=n+1; improved=True
    while improved:
        improved=False
        for L in range(1,m-1):
            for i in range(m-L+1):
                seg=seq[i:i+L]; rest=seq[:i]+seq[i+L:]
                p=seq[i-1]; q=seq[(i+L)%m]
                rem=-C[p,seg[0]]-C[seg[-1],q]+C[p,q]
                ra=np.array(rest); rb=np.roll(ra,-1)
                d=rem-C[ra,rb]+C[ra,seg[0]]+C[seg[-1],rb]
                k=int(d.argmin())
                if d[k]<-1e-3: seq=rest[:k+1]+seg+rest[k+1:]; improved=True
    z=seq.index(n); seq=seq[z+1:]+seq[:z]
    return [nodes[s] for s in seq]
out=[]
big=[g for g in gs if len(g)>=5]
img=np.full((len(big)*340,54*32+60,3),70,np.uint8)
for gi,g in enumerate(big):
    nodes=[(int(cand[m]),int(flip[m])) for m in g]
    ch=chain(nodes); out.append(ch)
    for k,(i,o) in enumerate(ch): img[gi*340:gi*340+320,60+k*32:60+(k+1)*32]=OP[i,o]
    cv2.putText(img,str(gi),(2,gi*340+160),cv2.FONT_HERSHEY_SIMPLEX,1.2,(0,255,255),3)
pickle.dump(out,open('invgroups.pkl','wb'))
cv2.imwrite('invg.png',img); print(img.shape,time.time()-t0)
