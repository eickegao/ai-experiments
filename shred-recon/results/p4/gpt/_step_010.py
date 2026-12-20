from common import *
print(P[1,:20,0]);print([(i,np.sum(P[i-1,:,0,0]<200),np.sum(P[i-1,:,-1,0]<200)) for i in [2,8,13,19,23,25,26,28]])
print(np.unique(P[18,:,10],axis=0))