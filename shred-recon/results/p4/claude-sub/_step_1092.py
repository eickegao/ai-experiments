
import numpy as np, pickle, cv2, json
red=pickle.load(open('letred.pkl','rb'))
R=lambda a,b:list(range(a,b+1))
orders={
 2:[31,32,33,34]+R(13,19)+R(0,12)+R(20,26)+[27,28,29,30]+R(35,43),
 3:[18,19,20,21]+R(36,43)+R(0,16)+R(28,31)+[17]+R(22,27)+R(32,35),
 4:[11,12,10,13]+R(17,35)+R(0,8)+[9,14,15,16]+R(36,43),
 6:[34,35,36,37]+R(13,19)+R(10,12)+R(0,8)+[9]+R(20,33)+[38],
}
for r,o in orders.items():
    ch,k=red[r]
    assert sorted(o)==list(range(len(ch))),(r,len(o),len(ch))
    red[r]=([ch[i] for i in o],2)
pickle.dump(red,open('letred2.pkl','wb'))
import final
s=open('final.py').read().replace("letred.pkl","letred2.pkl"); open('final.py','w').write(s)
import importlib; importlib.reload(final)
OP=final.OP; N=OP.shape[0]
ptype=np.load('ptype.npy')
short0=(OP[:,0,312:].reshape(N,-1).max(1)==0)
final.short=short0&(ptype!='P')
for i in np.where(short0&(ptype=='P'))[0]:
    for o in (0,1): final.OP[i,o,312:]=final.OP[i,o,311]
grids,usedg=final.build(photo_rows_file='photo_rows4.pkl')
final.render(grids)
pickle.dump(grids,open('grids_final2.pkl','wb'))
print(len(usedg),{k:int((g[...,0]>=0).sum()) for k,g in grids.items()})
