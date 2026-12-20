from classi import *;show(doo,'dall',48,.56)
print('blank min',[(i,int(get(i).min())) for i in blank if get(i).min()<250]);
for i in inv[:25]+gray[:55]:
 p=get(i);b,g,r=p.transpose(2,0,1);a=np.where((np.abs(g.astype(int)-203)<16).sum(1)>12)[0];print(i,' '.join(map(str,a[:12])))