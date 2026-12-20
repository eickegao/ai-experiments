
import numpy as np, pickle, cv2
import final
OP=final.OP; N=OP.shape[0]
ptype=np.load('ptype.npy')
short0=(OP[:,0,312:].reshape(N,-1).max(1)==0)
for i in np.where(short0&(ptype=='P'))[0]:
    for oo in (0,1): final.OP[i,oo,312:]=final.OP[i,oo,311]
grids=pickle.load(open('grids_final3.pkl','rb'))
R=lambda a,b:list(range(a,b+1))
g=grids['I']; row0=g[0].copy()
order=[33,34]+R(41,53)+R(27,32)+R(12,26)+R(0,11)+R(35,40)
assert sorted(order)==list(range(54))
g[0]=row0[order]
final.render(grids)
pickle.dump(grids,open('grids_final4.pkl','wb'))
im=cv2.imread('page1.png'); print(im.shape)
cv2.imwrite('banner.png',im[:320])
