
import numpy as np, pickle, cv2, time
from scipy.optimize import linear_sum_assignment
t0=time.time()
from solver import solve, CH
OP=np.load('OP.npy'); N=OP.shape[0]
CV=np.load('CV.npy')
short=(OP[:,0,312:].reshape(N,-1).max(1)==0)
feat=np.load('feat.npy'); iscream=feat[:,1]>0.3
ptype=np.load('ptype.npy')
grids=pickle.load(open('grids_final.pkl','rb'))
usedPL=set(grids['P'][...,0].ravel())|set(grids['L'][...,0].ravel())|set(grids['I'][0,:,0].ravel())
sd=[i for i in range(N) if short[i] and ptype[i]=='D' and i not in usedPL]
sb=[i for i in range(N) if short[i] and ptype[i]=='B' and i not in usedPL]
print(len(sd),len(sb))
base=[(i,0) for i in sd]+[(i,0) for i in sb[:max(0,54-len(sd))]]
base=base[:54]
row6=solve(base,allow_flip=True,iters=8)
pool=[i for i in range(N) if not short[i] and not iscream[i] and i not in usedPL and ptype[i] in 'DB']
print(len(pool))
def buildup(bottom):
    rows=[bottom]; usedd=set(i for i,o in bottom)
    for r in range(5,-1,-1):
        cur=rows[0]
        cand=[(i,o) for i in pool if i not in usedd for o in (0,1)]
        if len(cand)<len(cur)*2: break
        ci=np.array([i*2+o for i,o in cand]); ui=np.array([a*2+oa for a,oa in cur])
        Mv=np.minimum(CV[np.ix_(ci,ui)].T,80)  # [col k, cand]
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
            M=Mv.copy()
            for k in range(len(cur)):
                if k>0: l=nxt[k-1]; M[k]+=0.7*np.minimum(CH[l[0]*2+l[1],ci],80)
                if k<len(cur)-1: rg=nxt[k+1]; M[k]+=0.7*np.minimum(CH[ci,rg[0]*2+rg[1]],80)
        for x in nxt: usedd.add(x[0])
        rows.insert(0,nxt)
    return rows
A=buildup(row6)
B=buildup([(i,1-o) for i,o in reversed(row6)])
pickle.dump((A,B),open('doodle_rows.pkl','wb'))
def rend(rows):
    img=np.full((7*320,54*32,3),200,np.uint8)
    off=7-len(rows)
    for r,row in enumerate(rows):
        for c,x in enumerate(row): img[(r+off)*320:(r+off+1)*320,c*32:(c+1)*32]=OP[x[0],x[1]]
    return img
both=np.hstack([rend(A),np.zeros((2240,30,3),np.uint8),rend(B)])
cv2.imwrite('dtest.png',cv2.resize(both,None,fx=0.45,fy=0.45,interpolation=cv2.INTER_AREA)); print(time.time()-t0)
