open('util.py','w').write('''import cv2 as c, numpy as np,pickle
ps=pickle.load(open('ps','rb'));ps.update({-i:p[::-1,::-1] for i,p in ps.items()})
ids=list(range(1,361));short=list(range(277,349));long=[i for i in ids if i not in short]
letter=[i for i in ids if np.median(ps[i][::7,::7,0])==248]
def grid(ii,n=18,w=70,path='grid.jpg',height=480):
 h=height*w//96+23;out=np.full((h*((len(ii)+n-1)//n),n*(w+3),3),140,np.uint8)
 for j,i in enumerate(ii):
  y,x=divmod(j,n);y*=h;x*=w+3
  if not i:continue
  p=ps[i];a=c.resize(p,(w,w*len(p)//96),interpolation=c.INTER_AREA);out[y+21:y+21+len(a),x:x+w]=a;c.putText(out,str(i),(x+2,y+17),0,.54,(0,0,0),1,c.LINE_AA)
 c.imwrite(path,out)
def row(ii,h=480):return np.hstack([ps[i] if i else np.full((h,96,3),245,np.uint8) for i in ii])
def save(rows,num):
 a=np.full((2232,1728,3),255,np.uint8)
 for y,ii in enumerate(rows):
  for x,i in enumerate(ii):
   if i:a[y*480:y*480+len(ps[i]),x*96:x*96+96]=ps[i]
 c.imwrite('page%d.png'%num,a)
''');from util import *;from collections import Counter;print(Counter(tuple(np.median(ps[i][::7,::7],(0,1))) for i in ids).most_common(10));grid(ids[:90],18,56)