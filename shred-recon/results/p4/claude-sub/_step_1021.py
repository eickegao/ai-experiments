
import numpy as np, pickle
OP=np.load('OP.npy'); N=OP.shape[0]
feat=np.load('feat.npy'); iscream=feat[:,1]>0.3
short=(OP[:,0,312:].reshape(N,-1).max(1)==0)
ids=np.where(iscream)[0]
P=OP[ids,0].astype(int)
d=(P[...,0]-P[...,2])  # b-r
prof=np.percentile(d,25,axis=2)  # n,320
print(np.percentile(prof,[5,50,90,95,99]))
thr=(np.percentile(prof,50)+np.percentile(prof,99))/2
lines=[]
for k in range(len(ids)):
    ys=np.where(prof[k]>thr)[0]
    # group
    g=[];cur=[]
    for y in ys:
        if cur and y-cur[-1]>2: g.append(np.mean(cur));cur=[]
        cur.append(y)
    if cur: g.append(np.mean(cur))
    lines.append(g)
import collections
print(collections.Counter(len(g) for g in lines))
diffs=np.concatenate([np.diff(g) for g in lines if len(g)>1]); print(np.round(np.percentile(diffs,[5,25,50,75,95]),1))
for k in range(12): print(ids[k],short[ids[k]],np.round(lines[k],1))
pickle.dump((ids,lines),open('lines.pkl','wb'))
