
import numpy as np, pickle, cv2
OP=np.load('OP.npy'); N=OP.shape[0]
res=pickle.load(open('letrows2.pkl','rb'))
def isred(i,o):
    p=OP[i,o].astype(int); b,g,r=p[...,0],p[...,1],p[...,2]
    m=(r>200)&(g<190)&(b<190)&(r-g>40)
    return (m.sum(0)>200).any()
new={}
for rr in range(1,7):
    ch=res[rr][0]; ks=[k for k,(i,o) in enumerate(ch) if isred(i,o)]
    print(rr,len(ch),ks)
    new[rr]=(ch,ks[0] if ks else None)
pickle.dump(new,open('letred.pkl','wb'))
_,gr=pickle.load(open('sig_greet.pkl','rb'))
tiles=[]
for j,(i,o) in enumerate(gr):
    t=np.full((170,40,3),90,np.uint8); t[:,4:36]=OP[i,o,150:]; tiles.append(t)
g=cv2.resize(np.hstack(tiles),None,fx=3,fy=3,interpolation=cv2.INTER_CUBIC)
cv2.imwrite('greet.png',g); print(g.shape)
