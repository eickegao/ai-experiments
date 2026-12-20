
import numpy as np, pickle, cv2, time
t0=time.time()
OP=np.load('OP.npy'); N=OP.shape[0]
CH=np.load('CH.npy')
res=pickle.load(open('letrows.pkl','rb'))
def oropt(nodes):
    idx=[i*2+o for i,o in nodes]; n=len(idx)
    C=np.zeros((n+1,n+1),np.float32); C[:n,:n]=CH[np.ix_(idx,idx)]
    C=np.minimum(C,60)
    seq=list(range(n))+[n]
    def tot(s): return sum(C[s[k],s[(k+1)%len(s)]] for k in range(len(s)))
    improved=True; m=n+1
    while improved:
        improved=False
        for L in range(1,m-1):
            for i in range(m):
                # segment seq[i:i+L] (no wrap for simplicity)
                if i+L>m: break
                seg=seq[i:i+L]; rest=seq[:i]+seq[i+L:]
                p=seq[i-1]; q=seq[(i+L)%m]
                rem=-C[p,seg[0]]-C[seg[-1],q]+C[p,q]
                R=len(rest)
                ra=np.array(rest); rb=np.roll(ra,-1)
                delta=rem-C[ra,rb]+C[ra,seg[0]]+C[seg[-1],rb]
                k=int(delta.argmin())
                if delta[k]<-1e-3:
                    seq=rest[:k+1]+seg+rest[k+1:]; improved=True
    z=seq.index(n); seq=seq[z+1:]+seq[:z]
    return [nodes[s] for s in seq],[float(C[seq[k],seq[k+1]]) for k in range(n-1)]
res2={}
img=np.full((6*320,54*32,3),200,np.uint8)
for r in range(1,7):
    out,cs=oropt(res[r][0]); res2[r]=(out,cs)
    print(r,len(out),round(sum(res[r][1]),1),round(sum(cs),1),[(k,round(c)) for k,c in enumerate(cs) if c>12],time.time()-t0)
    for k,(i,o) in enumerate(out): img[(r-1)*320:r*320,k*32:(k+1)*32]=OP[i,o]
pickle.dump(res2,open('letrows2.pkl','wb'))
cv2.imwrite('let.png',img)
feat=np.load('feat.npy'); iscream=feat[:,1]>0.3
ph=pickle.load(open('ph.pkl','rb'))
nl=[i for i in np.where(iscream)[0] if i not in ph]
sh=np.full((320,len(nl)*34,3),90,np.uint8)
for k,i in enumerate(nl): sh[:,k*34:k*34+32]=OP[i,0]
cv2.imwrite('nolines.png',sh)
