
import numpy as np, pickle, cv2, json
red0=pickle.load(open('letred.pkl','rb'))
red=pickle.load(open('letred2.pkl','rb'))
R=lambda a,b:list(range(a,b+1))
ch,k=red0[2]
o=[31,32,33,34]+R(15,19)+R(0,12)+[13,14]+R(20,26)+[27,28,29,30]+R(35,43)
assert sorted(o)==list(range(44))
red[2]=([ch[i] for i in o],2)
pickle.dump(red,open('letred2.pkl','wb'))
import final
OP=final.OP; N=OP.shape[0]
ptype=np.load('ptype.npy')
short0=(OP[:,0,312:].reshape(N,-1).max(1)==0)
final.short=short0&(ptype!='P')
for i in np.where(short0&(ptype=='P'))[0]:
    for oo in (0,1): final.OP[i,oo,312:]=final.OP[i,oo,311]
grids,usedg=final.build(photo_rows_file='photo_rows4.pkl')
g=grids['L']
def isred(i,o):
    p=OP[i,o].astype(int); b,gg,r=p[...,0],p[...,1],p[...,2]
    m=(r>200)&(gg<190)&(b<190)&(r-gg>40)
    return (m.sum(0)>200).any()
for c in range(54):
    m,o=g[0,c]
    if m>=0 and c!=7 and isred(m,o):
        # orientation: red line x position should match row1's red piece
        tmp=g[0,7].copy(); g[0,7]=g[0,c]; g[0,c]=tmp; print('moved red from',c); break
# match orientation of row0 red piece to row1 red piece
def redx(i,o):
    p=OP[i,o].astype(int); m=(p[...,2]>200)&(p[...,1]<190)&(p[...,0]<190)
    return int(np.argmax(m.sum(0)))
m0,o0=g[0,7]; m1,o1=g[1,7]
if m0>=0 and m1>=0:
    print(redx(m0,o0),redx(m0,1-o0),redx(m1,o1))
    if abs(redx(m0,1-o0)-redx(m1,o1))<abs(redx(m0,o0)-redx(m1,o1)): g[0,7]=(m0,1-o0)
final.render(grids)
pickle.dump(grids,open('grids_final3.pkl','wb'))
print(len(usedg),{k:int((gg[...,0]>=0).sum()) for k,gg in grids.items()})
for k in range(1,5): print(cv2.imread(f'page{k}.png').shape)
