
import numpy as np, pickle, cv2, time
from scipy.optimize import linear_sum_assignment
from solver import CH
OP=np.load('OP.npy'); N=OP.shape[0]
CV=np.load('CV.npy')
short=(OP[:,0,312:].reshape(N,-1).max(1)==0)
ptype=np.load('ptype.npy')
old=pickle.load(open('photo_rows.pkl','rb'))
top=old[0]; W=len(top)
path,cs=pickle.load(open('photo_path.pkl','rb'))
def run(THR):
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
                if x[0] in used or short[x[0]]:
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
                        v=[min(60,CV[above[d+k][0]*2+above[d+k][1], var[k][0]*2+var[k][1]]) for k in range(L) if above[d+k] is not None]
                        if len(v)<max(1,L//2): continue
                        if d>0 and placed[d-1] is not None: v.append(min(60,CH[placed[d-1][0]*2+placed[d-1][1],var[0][0]*2+var[0][1]]))
                        if d+L<W and placed[d+L] is not None: v.append(min(60,CH[var[-1][0]*2+var[-1][1],placed[d+L][0]*2+placed[d+L][1]]))
                        sc=float(np.mean(v))-0.05*L
                        if best is None or sc<best[0]: best=(sc,si,var,d)
            if best is None or best[0]>THR: break
            sc,si,var,d=best
            for k,x in enumerate(var): placed[d+k]=x; used.add(x[0])
        free=[c for c in range(W) if placed[c] is None]
        for rep in range(2):
            free=[c for c in range(W) if placed[c] is None]
            cand=[(i,o) for i in range(N) if ptype[i]=='P' and not short[i] and i not in used for o in (0,1)]
            if not free or not cand: break
            ci=np.array([i*2+o for i,o in cand])
            M=np.zeros((len(free),len(cand)),np.float32)
            for a,c in enumerate(free):
                if above[c] is not None: M[a]+=np.minimum(CV[above[c][0]*2+above[c][1],ci],60)
                if c>0 and placed[c-1] is not None: M[a]+=0.7*np.minimum(CH[placed[c-1][0]*2+placed[c-1][1],ci],60)
                if c<W-1 and placed[c+1] is not None: M[a]+=0.7*np.minimum(CH[ci,placed[c+1][0]*2+placed[c+1][1]],60)
            rr,cc=linear_sum_assignment(M); seen=set()
            pairs=sorted(zip(rr,cc),key=lambda t:M[t[0],t[1]])
            if rep==0: pairs=pairs[:max(1,len(pairs)//2)]
            for a,b in pairs:
                i,o=cand[b]
                if i in seen: continue
                seen.add(i); placed[free[a]]=(i,o); used.add(i)
        rows.append(placed)
    return rows
for THR in (8,):
    rows=run(THR)
    pickle.dump(rows,open('photo_rows3.pkl','wb'))
    img=np.full((6*320,W*32,3),255,np.uint8)
    for r,row in enumerate(rows):
        for c,x in enumerate(row):
            if x: img[r*320:(r+1)*320,c*32:(c+1)*32]=OP[x[0],x[1]]
    cv2.imwrite('ptest3.png',img)
