from dr import *
for j,t in [(1,X[4]),(0,rev(X[2])+X[5][1:]),(2,X[3])]:
 print(j)
 for k,i in enumerate(t):
  p=get(i);print(str(k)+' '+str(i),''.join('%s%d/%d'%(c,x,y) for c,x,y in runs(p[0])),';', ''.join('%s%d/%d'%(c,x,y) for c,x,y in runs(p[-1])))
