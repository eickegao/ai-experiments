
import numpy as np, pickle, cv2
ph=pickle.load(open('ph.pkl','rb'))
OP=np.load('OP.npy'); N=OP.shape[0]
CH=np.load('CH.npy')
short=(OP[:,0,312:].reshape(N,-1).max(1)==0)
up={0:1,32:2,64:3,8:4,40:5,72:6}
rows={r:[] for r in range(1,7)}
unk=[]
for i,p in ph.items():
    done=False
    for d in (-1,0,1):
        if (p+d)%88 in up and (short[i]==(up[(p+d)%88]==6)): rows[up[(p+d)%88]].append((i,0));done=True;break
    if done: continue
    q=(311-p if short[i] else 319-p)
    for d in (-1,0,1):
        if (q+d)%88 in up and (short[i]==(up[(q+d)%88]==6)): rows[up[(q+d)%88]].append((i,1));done=True;break
    if not done: unk.append((i,p))
print({r:len(v) for r,v in rows.items()},unk)
def chain(nodes):
    idx=[i*2+o for i,o in nodes]; n=len(idx)
    C=CH[np.ix_(idx,idx)].copy(); np.fill_diagonal(C,1e9)
    order=np.dstack(np.unravel_index(np.argsort(C,axis=None),C.shape))[0]
    nxt=[-1]*n;prv=[-1]*n;head=list(range(n))  # union find via comp id
    comp=list(range(n)); cnt=0; costs=[]
    for a,b in order:
        if nxt[a]!=-1 or prv[b]!=-1 or comp[a]==comp[b]: continue
        nxt[a]=b;prv[b]=a; ca,cb=comp[a],comp[b]
        comp=[ca if x==cb else x for x in comp]; cnt+=1; costs.append(C[a,b])
        if cnt==n-1: break
    s=[k for k in range(n) if prv[k]==-1][0]; out=[];cs=[]
    while s!=-1:
        out.append(nodes[s]); 
        if nxt[s]!=-1: cs.append(C[s,nxt[s]])
        s=nxt[s]
    return out,cs
res={}
img=np.full((6*320,54*32,3),200,np.uint8)
for r in range(1,7):
    out,cs=chain(rows[r]); res[r]=(out,cs)
    print(r,len(out),np.round(sorted(cs)[-6:],1), [k for k,c in enumerate(cs) if c>15])
    for k,(i,o) in enumerate(out): img[(r-1)*320:r*320,k*32:(k+1)*32]=OP[i,o]
pickle.dump(res,open('letrows.pkl','wb'))
cv2.imwrite('let.png',img)
