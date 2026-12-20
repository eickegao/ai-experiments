from inv2 import *;print('rows')
for j in [2,3,4]:
 print(j,[(i,(get(i)[{2:272,3:48,4:16}[j],:,1]<240).sum().item()) for i in R[j] if (get(i)[{2:272,3:48,4:16}[j],:,1]<240).sum()<31]);
print('candidates',[(i,np.sum(get(i)[16,:,1]<240).item(),np.sum(get(i)[112,:,1]<240).item()) for k in list(map(int,x)) if k not in np.abs(sum(R,[])) for i in [k,-k] if (get(i)[16,:,1]<240).sum()>4 and (get(i)[112,:,1]<240).sum()>4 and (abs(get(i)[16,:,1].astype(int)-202)<25).sum()>3]);print('inv current',len(U));