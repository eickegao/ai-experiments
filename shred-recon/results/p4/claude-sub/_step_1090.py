
import numpy as np, pickle, cv2, json
red=pickle.load(open('letred.pkl','rb'))
ch,k=red[1]
order=[24,25,33,34]+list(range(35,42))+list(range(0,5))+list(range(26,33))+list(range(6,22))+[43,42,5,22,23]
assert sorted(order)==list(range(44)), sorted(order)
red[1]=([ch[i] for i in order],2)
pickle.dump(red,open('letred.pkl','wb'))
import final
OP=final.OP; N=OP.shape[0]
ptype=np.load('ptype.npy')
short0=(OP[:,0,312:].reshape(N,-1).max(1)==0)
final.short=short0&(ptype!='P')
for i in np.where(short0&(ptype=='P'))[0]:
    for o in (0,1): final.OP[i,o,312:]=final.OP[i,o,311]
grids,usedg=final.build(photo_rows_file='photo_rows4.pkl')
final.render(grids)
pickle.dump(grids,open('grids_final.pkl','wb'))
print(len(usedg),{k:int((g[...,0]>=0).sum()) for k,g in grids.items()})
for k in range(1,5): print(cv2.imread(f'page{k}.png').shape)
print(json.load(open('answers.json')))
