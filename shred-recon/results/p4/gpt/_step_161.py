from dr import *;print('remaining')
for j in [11,13,17,20,24,29,32,37,46,47,53,76,85,93,94]:
 t=T[j];p=row(t);print(j,len(t),[runs(x) for x in [p[:,0],p[:,-1],p[2],p[-3]]]);
print('piece N',edges([1505]));print('X4 left',edges(X[4][:3]));print('X2 right',edges(rev(X[2])[-3:]));print('left x3',edges(X[3][:3]));print('X6',edges(X[6][:6]));print('T1right',edges(X[5][-2:]));print('under box')
for j,t in enumerate(T):
 if j in [9,14,21,27,31,48,51]:continue
 ids2=[i for i in t if (get(i)[0,:,1]<210).sum()>=14 and (get(i)[2,:,1]<150).sum()<2];ids3=[i for i in t if (get(i)[-1,:,1]<210).sum()>=14 and (get(i)[-3,:,1]<150).sum()<2];
 if len(ids2+ids3)>0:print(j,ids2,ids3)
