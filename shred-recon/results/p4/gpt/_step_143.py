from analysisd import *
for j,t in enumerate(T[:12]):
 print(j,len(t),' | '.join(' '.join(str(c)+str(x)+'/'+str(y) for c,x,y in r) for r in edges(t)))
print('check')
for j in range(len(T)):
 if len(T[j])>1:
  d=dists(T[j]);v=np.diag(d,1);print(j,[(k,round(float(s),1)) for k,s in enumerate(v) if s>20])