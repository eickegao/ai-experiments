open('common.py','w').write('''import cv2,numpy as np
z=np.load('p.npz');P=z['p'];N=z['n'];
def get(i):
 if i==0:return np.full((320,32,3),255,np.uint8)
 p=P[abs(i)-1,:N[abs(i)-1]];return p if i>0 else p[::-1,::-1]
def row(ids):
 a=[get(i) for i in ids];h=min(map(len,a));return np.hstack([p[:h] for p in a])
def save(k,rows,bg=(255,255,255)):
 im=np.full((2232,1728,3),bg,np.uint8)
 for j,ids in enumerate(rows):
  if len(ids):
   r=row(ids)[:min(320,2232-320*j),:1728];im[320*j:320*j+len(r),:r.shape[1]]=r
 cv2.imwrite(f'page{k}.png',im)
def show(ids,name='s',num=32,frac=1):
 arr=[]
 for i in ids:
  a=np.full((350,44,3),170,np.uint8);p=get(i);a[23:23+len(p),6:38]=p;cv2.putText(a,str(i),(1,17),0,.42,(0,0,0));arr.append(a)
 while len(arr)%num:arr.append(a*0)
 cv2.imwrite(name+'.png',cv2.resize(np.vstack([np.hstack(arr[j:j+num]) for j in range(0,len(arr),num)]),None,fx=frac,fy=frac,interpolation=cv2.INTER_AREA))
''');from common import *
from collections import Counter
med=np.median(P[:,::5,::3],axis=(1,2)).astype(int);print(Counter(map(tuple,med)).most_common(20));print(Counter(map(tuple,P[:,10,10])).most_common(20));show(list(range(1,129)))