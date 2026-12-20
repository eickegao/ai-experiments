open('text.py','w').write('''from chain import *
from scipy.optimize import linear_sum_assignment as lsa
def tm(p):
 # p is 0..1 float, height x width
 a=p[:,:,-1];b=p[:,:,0];c=p[:,:,-2];d=p[:,:,1];
 def norm(x):return np.abs(x).sum(-1)
 diff=a[:,None]-b[None,:];d1=norm(diff);d2=norm(diff+.65*((a-c)[:,None]-(b-d)[None,:]));d3=norm(diff+.85*(a-c)[:,None])+norm(diff-.85*(b-d)[None,:]);
 D=(d1*.6+d2*.35+d3*.2);D+=.16*norm((a-c)[:,None]+(b-d)[None,:]);return D

def letterink(p):return np.clip((190.-p[:,:,:,2])/156,0,1)
def arrange(l,f=letterink,cut=.3,lim=1e5):
 p=np.array([get(i) for i in l]);D=tm(f(p));rr,hh=join(l,D,False,cut,lim);return rr

def splitshow(groups,name='pieces',width=46,scale=1,pr=True):
 lines=[]
 for g in groups:
  r=[]
  for l in g:
   if len(r)+len(l)>width:lines.append(r);r=[]
   r+=l+[0]
  if len(r):lines.append(r)
  if pr:print(g)
 stack(lines,name,width,scale)
''');from let import *;from text import *;groups=[arrange(l) for l in inks];splitshow(groups)