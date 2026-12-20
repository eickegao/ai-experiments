open('dw.py','w').write('''from invwork import *
Doo=list(map(int,doodle));bottom=sorted(i for i in Doo if N[i-1]==312);upper=sorted(set(Doo)-set(bottom))
def dists(l):
 p=np.array([get(i) for i in l]);a=(255.-p.astype('f'))/220
 def feat(q):
  v=q[:,:,0];w=q[:,:,1];z=q[:,:,2];h=q[:,:,3];
  # (side lengths x color)
  out=np.concatenate([v,.45*(v+.9*(v-w)),.25*w],axis=1);return out.reshape(len(l),-1)
 le=feat(a);ri=feat(a[:,:,::-1]);
 def norm(v):return (v*v).sum(1)
 d=norm(le)[None,:]+norm(ri)[:,None]-2*ri@le.T;return np.maximum(0,d)
def match(u,cut=3,lim=1e6):
 l=u+[-i for i in u];d=dists(l);rr,hh=join(l,d,True,cut,lim);return rr,hh
def drawgroup(rr,name='g',width=46,scale=.7):
 print('groups',len(rr),'sizes',[len(l) for l in rr if len(l)>1]);lines=[];lab=[];r=[];ll=[]
 for j,l in enumerate(rr):
  if len(r)+len(l)>width:lines.append(r);lab.append(ll);r=[];ll=[]
  ll.append((len(r),j));r+=l+[0]
 if r:lines.append(r);lab.append(ll)
 a=np.full((len(lines)*365,width*32,3),155,np.uint8)
 for j,r in enumerate(lines):
  p=row(r[:width]);a[j*365+36:j*365+36+len(p),:p.shape[1]]=p
  for col,k in lab[j]:cv2.putText(a,str(k),(col*32,j*365+27),0,.88,(0,0,0),2)
 cv2.imwrite(name+'.png',cv2.resize(a,None,fx=scale,fy=scale,interpolation=cv2.INTER_AREA))
if __name__=='__main__':
 B,h=match(bottom,cut=1.2,lim=22);print(B);drawgroup(B,'bg',40,1)
 T,h=match(upper,cut=2,lim=28);drawgroup(T,'ug',60,.67)
''');exec(open('dw.py').read())