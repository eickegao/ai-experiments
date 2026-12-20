
import numpy as np, pickle, cv2
from scipy.ndimage import binary_dilation
from solver import solve
OP=np.load('OP.npy'); N=OP.shape[0]
feat=np.load('feat.npy'); iscream=feat[:,1]>0.3
res,rm,rs=pickle.load(open('solved.pkl','rb'))
def slateprof(i,o):
    hsv=cv2.cvtColor(OP[i,o],cv2.COLOR_BGR2HSV).astype(int)
    m=(hsv[...,2]<120)&(hsv[...,1]<160)
    return m[:,2:30].sum(1)>=1
ref=np.zeros(320,bool)
for i,o in rm[-3:]: ref|=slateprof(i,o)
print(np.where(ref)[0][[0,-1]] if ref.any() else None, ref.sum())
ref=binary_dilation(ref,iterations=3)
nodes=[]
for i in range(N):
    if iscream[i]: continue
    for o in (0,1):
        p=slateprof(i,o); s=p.sum()
        if 8<=s<=60 and (p&ref).sum()/s>=0.9: nodes.append((i,o)); break
print(len(nodes))
r=solve(nodes,allow_flip=False)
img=np.full((320,len(r)*32,3),120,np.uint8)
for j,(i,o) in enumerate(r): img[:,j*32:(j+1)*32]=OP[i,o]
ys=np.where(ref)[0]
sig=cv2.resize(img[max(0,ys[0]-30):ys[-1]+30],None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC)
g=pickle.load(open('row0ink.pkl','rb'))
gr=solve(g,allow_flip=False)
pickle.dump((r,gr),open('sig_greet.pkl','wb'))
gi=np.full((120,len(gr)*32,3),120,np.uint8)
for j,(i,o) in enumerate(gr): gi[:,j*32:(j+1)*32]=OP[i,o,200:]
gi=cv2.resize(gi,None,fx=3,fy=3,interpolation=cv2.INTER_CUBIC)
W=max(sig.shape[1],gi.shape[1])
can=np.full((sig.shape[0]+gi.shape[0]+10,W,3),60,np.uint8)
can[:sig.shape[0],:sig.shape[1]]=sig; can[sig.shape[0]+10:,:gi.shape[1]]=gi
cv2.imwrite('zoom2.png',can); print(can.shape)
