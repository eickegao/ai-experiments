s=open('extract.py').read();s=s[:s.index(' for i,j')]+''' er,ec=np.where((abs(X)>14)|(abs(Y)>n/2-2));xs=xx[er,ec];ys=yy[er,ec];xf=xs.astype(int);yf=ys.astype(int);v=0;z=0
 for dx,dy in [(0,0),(0,1),(1,0),(1,1)]:
  u=xf+dx;t=yf+dy
  mask=(abs((u-x)*co+(t-y)*si)<15.976)&(abs((t-y)*co-(u-x)*si)<n/2-.06)
  weight=(mask*(1-abs(xs-u))*(1-abs(ys-t)))[:,None];v+=weight*a[t,u];z+=weight
 q[er,ec]=np.clip(np.round(v/np.maximum(z,1e-8)),0,255).astype('uint8')
'''+s[s.index(' out.append'):];open('extract.py','w').write(s);exec(s.replace('][:30]','][:0]'));from common import *;print([(i,np.sum(P[i-1,:,0,0]<200),np.sum(P[i-1,:,-1,0]<200)) for i in [2,8,13,19,23,25,26,28]])