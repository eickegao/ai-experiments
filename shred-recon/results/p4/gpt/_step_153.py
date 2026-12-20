from dr import *
topbar=[i for k in upper for i in [k,-k] if np.sum(get(i)[308].max(1)<100)>28];print(len(topbar),topbar);print('unused',set(topbar)-set(X[3]));
print('text',[(i) for k in upper for i in [k,-k] if np.sum(get(i)[316].max(1)<100)>28]);
print('yellow total')
for i in [*X[4][25:42]]:
 p=get(i);w=np.where(p.max(2)<98);print(i,(w[1].min(),w[1].max(),w[0].min(),w[0].max()) if len(w[0]) else None)
print('T1 top',X[5]);print('T2 val');