from p4 import *;import itertools
def p(z):
 a=side(z);k=np.where(a.mean(1)<225)[0];return [(x[0].item(),x[-1].item()) for x in np.split(k,np.where(np.diff(k)>1)[0]+1) if len(x)]
for i in [-327,-333,-277,345,324,304,-329,316,335,-297,-337,326]:print(i,[(309-y,309-x) for x,y in p(-i)],p(i))
for i in D:print(i,np.where(side(i,1).mean(1)<215)[0][::6])