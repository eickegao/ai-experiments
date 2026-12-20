open('render.py','w').write('''from p1 import *
from p2 import *
from p3 import *
from p4 import *
pages=[[[0,0]+r+[0,0] for r in photo]+[[0,-317]+cap+[0,0]],invoice,lett,draw]
def render(src,path='final'):
 for n,pg in enumerate(pages):
  out=np.full((2232,1728,3),255,np.uint8)
  for y,rr in enumerate(pg):
   for x,i in enumerate(rr):
    if i:
     p=src[abs(i)];p=p if i>0 else p[::-1,::-1];out[y*480:y*480+len(p),x*96:x*96+96]=p
  c.imwrite(path+str(n+1)+'.png',out)
if __name__=='__main__':render(pickle.load(open('rec','rb')))
''');s=open('invert.py').read().replace('f=np.clip(f,0,255)','''f=np.clip(f,0,255)
 bad=s[:,0]<.42
 if bad.any():
  im=f.reshape(h,96,3);im.reshape(-1,3)[bad]=c.medianBlur(im,3).reshape(-1,3)[bad]''');open('invert.py','w').write(s)
open('reconstruct.py','w').write('''from invert import *
from render import pages,render
from concurrent.futures import ThreadPoolExecutor
rec={};log={}
def process(i):
 f,d,uv=solve(i,it=15);m=f.shape[0]
 u,v=uv.T;edge=(u<.6)|(u>94.4)|(v<.6)|(v>m-1.6)
 err=abs(d).mean(1);log[i]=(np.std(d),np.sum(err>20),np.max(err[edge]),np.sum(err[edge]>5))
 rec[i]=np.uint8(f.round())
with ThreadPoolExecutor(4) as pool:list(pool.map(process,[abs(i) for pg in pages for r in pg for i in r if i]))
pickle.dump(rec,open('rec','wb'));pickle.dump(log,open('log','wb'));render(rec)
print(sorted([(i,*np.round(z,2).tolist()) for i,z in log.items()],key=lambda x:-x[3])[:30])
''');exec(open('reconstruct.py').read())