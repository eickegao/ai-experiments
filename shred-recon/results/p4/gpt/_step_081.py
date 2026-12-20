s=open('lefinal.py').read().replace('free=[','if j in [5,6]:ids[42:46]=[[-1473,411,1117,-639],[-535,-1127,1141,640]][j-5]\n free=[');open('lefinal.py','w').write(s);exec(s)
from common import *;x=np.setdiff1d(other,np.load('phids.npy'));from collections import Counter
c=Counter(map(tuple,P[x-1,::3,::3].reshape(-1,3).astype(int).tolist()));print(c.most_common(60))