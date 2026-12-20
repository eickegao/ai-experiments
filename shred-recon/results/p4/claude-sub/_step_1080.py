
import numpy as np, pickle, cv2
from scipy.optimize import linear_sum_assignment
from solver import CH
OP=np.load('OP.npy'); N=OP.shape[0]
short=(OP[:,0,312:].reshape(N,-1).max(1)==0)
feat=np.load('feat.npy'); iscream=feat[:,1]>0.3
mn=OP.min(-1).astype(int)
rows=pickle.load(open('photo_rows.pkl','rb'))
inrows=set(x[0] for r in rows for x in r if x)
L=[];R=[]
for i in range(N):
    if iscream[i] or i in inrows: continue
    for o in (0,1):
        h=312 if short[i] else 320
        a=mn[i,o,120:300]  # rows, 32 cols
        colnw=(a<240).mean(0)  # per col fraction nonwhite
        left_white=colnw[:6].mean()<0.1; right_photo=colnw[-6:].mean()>0.85
        right_white=colnw[-6:].mean()<0.1; left_photo=colnw[:6].mean()>0.85
        if left_white and right_photo: L.append((i,o,short[i])); break
        if right_white and left_photo: R.append((i,o,short[i])); break
print(len(L),L); print(len(R),R)
pickle.dump((L,R),open('photo_edges.pkl','wb'))
