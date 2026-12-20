from groups import *;print('len',len(T));
for j in range(33):
 t=T[j];p=row(t);print(j,len(t),'side',np.sum(p[:,0,:].min(1)<200),np.sum(p[:,-1,:].min(1)<200),'t/b',np.sum(p[0].min(1)<200),np.sum(p[-1].min(1)<200))
print('top border')
for i in upper:
 for s in [i,-i]:
  p=get(s);m=(p.max(2)<90)
  if m[309].sum()>12:print(s,end=' ')
print()
print('box below')
for i in upper:
 for s in [i,-i]:
  p=get(s);m=(p.max(2)<120)
  if m[0].sum()>10 and m[1].sum()<20 and m[4].sum()<6:print(s,end=' ')
