
import numpy as np, pickle, collections
ids,lines=pickle.load(open('lines.pkl','rb'))
OP=np.load('OP.npy'); N=OP.shape[0]
short=(OP[:,0,312:].reshape(N,-1).max(1)==0)
ph={}
for i,g in zip(ids,lines):
    if len(g)==0: continue
    p=np.round((np.array(g)-0.5))%88
    # majority
    c=collections.Counter(p.astype(int)).most_common(1)[0]
    ph[i]=c[0]
print('long',sorted(collections.Counter(v for i,v in ph.items() if not short[i]).items()))
print('short',sorted(collections.Counter(v for i,v in ph.items() if short[i]).items()))
print('nolines long/short',sum(1 for i in ids if i not in ph and not short[i]),sum(1 for i in ids if i not in ph and short[i]))
pickle.dump(ph,open('ph.pkl','wb'))
