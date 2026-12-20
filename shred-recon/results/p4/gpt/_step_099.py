from inv2 import *;print(len(np.load('phids.npy')));print(len(x),len(blank)+len(doodle)+len(U)+len(sum(R,[])));print([(i,int(((get(i)[112,:,1]<240)).sum())) for i in R[4] if (get(i)[112,:,1]<240).sum()<30]);
for y in [16,112]:
 can=[]
 for i in np.r_[ids,-ids]:
  p=get(i);a=p[y:y+2].astype(int);b=p[y-4:y-2];
  if ((np.max(abs(a-203),axis=2)<29)&(b.min(2)>247)).sum()>10:can.append(int(i))
 print(len(can),set(can)-set(R[4]),set(R[4])-set(can))