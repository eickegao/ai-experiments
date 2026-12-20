
import numpy as np, pickle, cv2, time
t0=time.time()
OP=np.load('OP.npy'); N=OP.shape[0]
res=pickle.load(open('letrows.pkl','rb'))
G=OP.astype(np.float32).mean(-1)  # N,2,320,32
def tolcost(nodes):
    A=np.stack([G[i,o,:,30] for i,o in nodes]); B=np.stack([G[i,o,:,1] for i,o in nodes])  # n,320
    n=len(nodes)
    def one(X,Y):  # mean_y min_s |X[a,y]-Y[b,y+s]|
        best=np.full((n,n,320),1e9,np.float32)
        for s in range(-3,4):
            Ys=np.roll(Y,s,axis=1)
            best=np.minimum(best,np.abs(X[:,None,:]-Ys[None,:,:])+abs(s)*2)
        return best[:,:,4:306].mean(2)
    return one(A,B)+one(B,A).T
def oropt(nodes,C0):
    n=len(nodes)
    C=np.zeros((n+1,n+1),np.float32); C[:n,:n]=C0; np.fill_diagonal(C,1e6)
    seq=list(range(n))+[n]; m=n+1
    # greedy init
    improved=True
    while improved:
        improved=False
        for L in range(1,m-1):
            for i in range(m-L+1):
                seg=seq[i:i+L]; rest=seq[:i]+seq[i+L:]
                p=seq[i-1]; q=seq[(i+L)%m]
                rem=-C[p,seg[0]]-C[seg[-1],q]+C[p,q]
                ra=np.array(rest); rb=np.roll(ra,-1)
                delta=rem-C[ra,rb]+C[ra,seg[0]]+C[seg[-1],rb]
                k=int(delta.argmin())
                if delta[k]<-1e-3:
                    seq=rest[:k+1]+seg+rest[k+1:]; improved=True
    z=seq.index(n); seq=seq[z+1:]+seq[:z]
    return [nodes[s] for s in seq],[float(C[seq[k],seq[k+1]]) for k in range(n-1)]
res3={}
img=np.full((6*320,54*32,3),200,np.uint8)
for r in range(1,7):
    nodes=res[r][0]
    C0=tolcost(nodes)
    out,cs=oropt(nodes,C0); res3[r]=(out,cs)
    print(r,len(out),round(sum(cs),1),[(k,round(c,1)) for k,c in enumerate(cs) if c>np.median(cs)*2.5],round(np.median(cs),1),time.time()-t0)
    for k,(i,o) in enumerate(out): img[(r-1)*320:r*320,k*32:(k+1)*32]=OP[i,o]
pickle.dump(res3,open('letrows3.pkl','wb'))
cv2.imwrite('let.png',img)
