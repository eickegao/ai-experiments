
import numpy as np, pickle, cv2, time
from scipy.optimize import linear_sum_assignment
t0=time.time()
from solver import solve, CH
OP=np.load('OP.npy'); N=OP.shape[0]
CV=np.load('CV.npy')
short=(OP[:,0,312:].reshape(N,-1).max(1)==0)
feat=np.load('feat.npy'); iscream=feat[:,1]>0.3
ptype=np.load('ptype.npy')
mn=OP.min(-1).astype(int)
top=[]
for i in range(N):
    if iscream[i] or short[i]: continue
    for o in (0,1):
        if mn[i,o,5:85,4:28].mean()>250 and (mn[i,o,110:318,3:29]<248).mean()>0.9:
            top.append((i,o)); break
print('top row',len(top))
toprow=solve(top,allow_flip=False)
Wp=len(toprow)
rows=[toprow]
usedp=set(i for i,o in toprow)
Pset=[i for i in range(N) if ptype[i]=='P' and not short[i]]
for r in range(1,6):
    cur=rows[-1]
    cand=[(i,o) for i in Pset if i not in usedp for o in (0,1)]
    if len(cand)<2: break
    ci=np.array([i*2+o for i,o in cand]); ui=np.array([a*2+oa for a,oa in cur])
    Mv=np.minimum(CV[np.ix_(ui,ci)],80)
    M=Mv.copy(); nxt=None
    for it in range(4):
        rr,cc=linear_sum_assignment(M)
        new=[None]*len(cur); seen=set()
        for a,b in sorted(zip(rr,cc),key=lambda t:M[t[0],t[1]]):
            i,o=cand[b]
            if i in seen: continue
            seen.add(i); new[a]=(i,o)
        for k in range(len(cur)):
            if new[k] is None:
                for b in np.argsort(M[k]):
                    i,o=cand[b]
                    if i not in seen: seen.add(i); new[k]=(i,o); break
        nxt=new
        # add H terms
        M=Mv.copy()
        for k in range(len(cur)):
            if k>0 and nxt[k-1] is not None:
                l=nxt[k-1]; M[k]+=0.7*np.minimum(CH[l[0]*2+l[1],ci],80)
            if k<len(cur)-1 and nxt[k+1] is not None:
                rgt=nxt[k+1]; M[k]+=0.7*np.minimum(CH[ci,rgt[0]*2+rgt[1]],80)
    nxt=[x for x in nxt]
    for x in nxt:
        if x: usedp.add(x[0])
    rows.append(nxt)
print(len(usedp),len(Pset),time.time()-t0)
pickle.dump(rows,open('photo_rows.pkl','wb'))
img=np.full((6*320,Wp*32,3),255,np.uint8)
for r,row in enumerate(rows):
    for c,x in enumerate(row):
        if x: img[r*320:(r+1)*320,c*32:(c+1)*32]=OP[x[0],x[1]]
cv2.imwrite('ptest.png',img)
