
code=r'''
import numpy as np
CH=np.load('CH.npy')
def solve(nodes,allow_flip=True,cap=80,iters=6):
    """nodes: list of (piece,o). returns ordered list of (piece,o)."""
    n=len(nodes)
    if n<=1: return list(nodes)
    # oriented index: k*2+f where f=0 as given, 1 flipped ; dummy = 2n
    ix=[]
    for i,o in nodes: ix+= [i*2+o, i*2+(1-o)]
    C=np.zeros((2*n+2,2*n+2),np.float32)
    C[:2*n,:2*n]=np.minimum(CH[np.ix_(ix,ix)],cap)
    D=2*n
    seq=[2*k for k in range(n)]+[D]
    m=n+1
    def fl(x): return x if x>=D else x^1
    improved=True; it=0
    while improved and it<iters:
        improved=False; it+=1
        for L in range(1,m-1):
            i=0
            while i+L<=m:
                seg=seq[i:i+L]; rest=seq[:i]+seq[i+L:]
                p=seq[i-1]; q=seq[(i+L)%m]
                base=C[p,seg[0]]+C[seg[-1],q]
                ra=np.array(rest); rb=np.roll(ra,-1)
                gap=C[ra,rb]
                best=(-1e-3,None,None)
                for variant in ((0,1) if allow_flip else (0,)):
                    s=seg if variant==0 else [fl(x) for x in reversed(seg)]
                    if D in s and variant==1: continue
                    d=-base+C[p,q]-gap+C[ra,s[0]]+C[s[-1],rb]
                    k=int(d.argmin())
                    if d[k]<best[0]: best=(d[k],k,s)
                if best[1] is not None:
                    seq=rest[:best[1]+1]+best[2]+rest[best[1]+1:]; improved=True
                i+=1
    z=seq.index(D); seq=seq[z+1:]+seq[:z]
    out=[]
    for x in seq:
        i,o=nodes[x//2]; out.append((i,o if x%2==0 else 1-o))
    return out
'''
open('solver.py','w').write(code)
import numpy as np, pickle, cv2, time
t0=time.time()
from solver import solve
OP=np.load('OP.npy'); N=OP.shape[0]
out=pickle.load(open('invgroups.pkl','rb'))
ptype=np.load('ptype.npy')
hsv=np.stack([cv2.cvtColor(OP[i,0],cv2.COLOR_BGR2HSV) for i in range(N)]).astype(int)
H,S,V=hsv[...,0],hsv[...,1],hsv[...,2]
red=(((H<8)|(H>170))&(S>150)&(V>150)).mean((1,2))
teal=((H>75)&(H<95)&(S>120)&(V>100)).mean((1,2))
slate=((V<110)&(S<140)).mean((1,2))
msg=[i for i in range(N) if ptype[i]=='D' and (red[i]+teal[i])>0.04]
sig=[i for i in range(N) if ptype[i] in 'DI' and slate[i]>0.02 and ptype[i]=='D']
print(len(msg),len(sig))
res={}
rows=[]
for gi,g in enumerate(out):
    if gi in (3,6,7): continue
    r=solve(g); res[gi]=r; rows.append((str(gi),r))
rm=solve([(i,0) for i in msg]); rows.append(('M',rm))
rs=solve([(i,0) for i in sig]); rows.append(('S',rs))
pickle.dump((res,rm,rs),open('solved.pkl','wb'))
img=np.full((len(rows)*330,54*32+60,3),70,np.uint8)
for k,(nm,r) in enumerate(rows):
    for j,(i,o) in enumerate(r[:54]): img[k*330:k*330+320,60+j*32:60+(j+1)*32]=OP[i,o]
    cv2.putText(img,nm,(2,k*330+160),cv2.FONT_HERSHEY_SIMPLEX,1.2,(0,255,255),3)
cv2.imwrite('rows.png',img); print(img.shape,time.time()-t0)
cv2.imwrite('rowsA.png',img[:330*5]);cv2.imwrite('rowsB.png',img[330*5:330*10]);cv2.imwrite('rowsC.png',img[330*10:])
