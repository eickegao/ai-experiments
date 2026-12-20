from dr import *;X[4]=rev(X[4]);X[5]=X[5][1:];X[7]=X[7][:8]
for j,t in enumerate(X):
 print(j,len(t),' | '.join(' '.join(str(c)+str(x)+'/'+str(y) for c,x,y in r) for r in edges(t)[:3]));print('bottom',edges(t)[3][:18])