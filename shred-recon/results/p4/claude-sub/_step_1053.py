
import numpy as np, pickle, cv2, time
t0=time.time()
from solver import solve, CH
OP=np.load('OP.npy'); N=OP.shape[0]
ptype=np.load('ptype.npy')
P=[i for i in range(N) if ptype[i]=='P']
r=solve([(i,0) for i in P],cap=60,iters=4)
cs=[CH[r[k][0]*2+r[k][1], r[k+1][0]*2+r[k+1][1]] for k in range(len(r)-1)]
pickle.dump((r,cs),open('photo_path.pkl','wb'))
cuts=[k for k,c in enumerate(cs) if c>22]
print(len(r),time.time()-t0, np.round(np.percentile(cs,[50,75,90,95]),1))
print(np.diff([-1]+cuts+[len(r)-1]))
