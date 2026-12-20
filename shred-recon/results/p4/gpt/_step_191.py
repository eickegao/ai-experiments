from warp import *;from collections import Counter
p=[]
for i in letter:
 u,v,t,n=coord(i);p.extend(t[(abs(u)<16)&(abs(v)<n/2)&(t[:,:,2]<40)&(t[:,:,1]<65)].astype(int).tolist())
print(Counter(map(tuple,p)).most_common(12));
for i in [31,36,976,132,101,1197]:
 u,v,t,n=coord(i);a=t[(abs(u)<16)&(abs(v)<n/2)].astype(int);print(i,Counter(map(tuple,a.tolist())).most_common(5))