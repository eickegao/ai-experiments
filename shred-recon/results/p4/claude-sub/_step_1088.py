
import numpy as np, pickle, cv2, time
from scipy.optimize import linear_sum_assignment
from solver import CH
OP=np.load('OP.npy'); N=OP.shape[0]
CV=np.load('CV.npy').copy()
short0=(OP[:,0,312:].reshape(N,-1).max(1)==0)
ptype=np.load('ptype.npy')
short=short0&(ptype!='P')
old=pickle.load(open('photo_rows.pkl','rb'))
top=old[0]; W=len(top)
path,cs=pickle.load(open('photo_path.pkl','rb'))
segs=[];s=0
for k,c in enumerate(cs):
    if c>22: segs.append(path[s:k+1]); s=k+1
segs.append(path[s:])
used=set(i for i,o in top)
def clean(segs):
    out=[]
    for sg in segs:
        cur=[]
        for x in sg:
            if x[0] in used:
                if cur: out.append(cur); cur=[]
            else: cur.append(x)
        if cur: out.append(cur)
    return out
def fl(ch): return [(i,1-o) for i,o in reversed(ch)]
rows=[top]
for r in range(1,6):
    above=rows[-1]; segs=clean(segs)
    placed=[None]*W
    while True:
        best=None
        for si,sg in enumerate(segs):
            if len(sg)<2 or any(x[0] in used for x in sg): continue
            for var in (sg,fl(sg)):
                L=len(var)
                for d in range(0,W-L+1):
                    if any(placed[d+k] is not None for k in range(L)): continue
                    v=[CV[above[d+k][0]*2+above[d+k][1], var[k][0]*2+var[k][1]] for k in range(L) if above[d+k] is not None]
                    v=[x for x in v if x<1e8]
                    if not v: continue
                    sc=float(np.mean(np.minimum(v,60)))-0.15*L
                    if best is None or sc<best[0]: best=(sc,si,var,d)
        if best is None or best[0]>13: break
        sc,si,var,d=best
        for k,x in enumerate(var): placed[d+k]=x; used.add(x[0])
    free=[c for c in range(W) if placed[c] is None]
    cand=[(i,o) for i in range(N) if ptype[i]=='P' and i not in used for o in (0,1)]
    if free and cand:
        ci=np.array([i*2+o for i,o in cand])
        M=np.zeros((len(free),len(cand)),np.float32)
        for a,c in enumerate(free):
            if above[c] is not None: M[a]+=np.minimum(CV[above[c][0]*2+above[c][1],ci],60)
            if c>0 and placed[c-1] is not None: M[a]+=0.7*np.minimum(CH[placed[c-1][0]*2+placed[c-1][1],ci],60)
            if c<W-1 and placed[c+1] is not None: M[a]+=0.7*np.minimum(CH[ci,placed[c+1][0]*2+placed[c+1][1]],60)
        rr,cc=linear_sum_assignment(M); seen=set()
        for a,b in sorted(zip(rr,cc),key=lambda t:M[t[0],t[1]]):
            i,o=cand[b]
            if i in seen: continue
            seen.add(i); placed[free[a]]=(i,o); used.add(i)
    rows.append(placed)
    print(r,sum(x is not None for x in placed),len(free))
pickle.dump(rows,open('photo_rows4.pkl','wb'))
import final
final.short=short
for i in np.where(short0&(ptype=='P'))[0]:
    for o in (0,1): final.OP[i,o,312:]=final.OP[i,o,311]
grids,usedg=final.build(photo_rows_file='photo_rows4.pkl')
final.render(grids)
pickle.dump(grids,open('grids_final.pkl','wb'))
print(len(usedg),{k:int((g[...,0]>=0).sum()) for k,g in grids.items()})
