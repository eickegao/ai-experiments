
import numpy as np, pickle, cv2, time
from scipy.ndimage import binary_dilation
t0=time.time()
from solver import solve, CH
OP=np.load('OP.npy'); N=OP.shape[0]
CV=np.load('CV.npy')
ptype=np.load('ptype.npy')
out=pickle.load(open('invgroups.pkl','rb'))
mn=OP[:,:,:,2:30].min(-1); prof=((mn<200).sum(-1)>=1)
inbig=set(i for g in (0,1,2,4,5) for i,o in out[g])
def gather(gl):
    ref=np.zeros(320,bool)
    for g in gl:
        for i,o in out[g]: ref|=prof[i,o]
    ref=binary_dilation(ref,iterations=3)
    nodes=[]
    for i in range(N):
        if ptype[i]!='I' or i in inbig: continue
        best=None
        for o in (0,1):
            p=prof[i,o]; s=p.sum()
            if s<10: continue
            f=(p&ref).sum()/s
            if f>=0.9 and (best is None or f>best[0]): best=(f,o)
        if best: nodes.append((i,best[1]))
    return nodes
rows=[]
for gl in ([10],[12],[14]):
    nd=gather(gl); r=solve(nd,allow_flip=False); rows.append(r); print(gl,len(nd))
pickle.dump(rows,open('ansrows.pkl','wb'))
for k,r in enumerate(rows):
    img=np.full((320,len(r)*32,3),255,np.uint8)
    for j,(i,o) in enumerate(r): img[:,j*32:(j+1)*32]=OP[i,o]
    cv2.imwrite(f'ans{k}.png',img)
# photo stacking
r,cs=pickle.load(open('photo_path.pkl','rb'))
cuts=[k for k,c in enumerate(cs) if c>30]
segs=[];s=0
for k in cuts+[len(r)-1]:
    segs.append(r[s:k+1]); s=k+1
segs=sorted(segs,key=len,reverse=True)
print([len(s) for s in segs])
def flipc(c): return [(i,1-o) for i,o in reversed(c)]
long=[s for s in segs if len(s)>=4]
placed={0:{c:long[0][c] for c in range(len(long[0]))}}  # row -> {col: (i,o)}
W=len(long[0])
rem=long[1:]
def vcost(top,bot):  # dicts col->(i,o)
    cols=[c for c in top if c in bot]
    if len(cols)<min(4,len(bot)): return None
    return float(np.mean([CV[top[c][0]*2+top[c][1], bot[c][0]*2+bot[c][1]] for c in cols]))
while rem:
    best=None
    for ci,ch in enumerate(rem):
        for var in (ch,flipc(ch)):
            for d in range(-2,W+3-len(var)):
                cand={d+k:var[k] for k in range(len(var))}
                rows_=sorted(placed)
                for R in range(rows_[0]-1,rows_[-1]+2):
                    if R in placed and any(c in placed[R] for c in cand): continue
                    costs=[]
                    if R-1 in placed:
                        v=vcost(placed[R-1],cand); 
                        if v is not None: costs.append(v)
                    if R+1 in placed:
                        v=vcost(cand,placed[R+1])
                        if v is not None: costs.append(v)
                    if not costs: continue
                    if max(rows_[-1],R)-min(rows_[0],R)>6: continue
                    c=np.mean(costs)
                    if best is None or c<best[0]: best=(c,ci,cand,R)
    if best is None: break
    c,ci,cand,R=best
    placed.setdefault(R,{}).update(cand); rem.pop(ci)
print({R:len(v) for R,v in sorted(placed.items())},len(rem),time.time()-t0)
pickle.dump(placed,open('photo_placed.pkl','wb'))
R0=min(placed);C0=min(min(v) for v in placed.values());C1=max(max(v) for v in placed.values())
img=np.full(((max(placed)-R0+1)*320,(C1-C0+1)*32,3),(200,120,200),np.uint8)
for R,v in placed.items():
    for c,(i,o) in v.items(): img[(R-R0)*320:(R-R0+1)*320,(c-C0)*32:(c-C0+1)*32]=OP[i,o]
cv2.imwrite('photo.png',img); print(img.shape,C0,C1)
