open('photo.py','w').write('''from sets import *
phs=[i for i in short if i not in letter and i in [282,290,291,301,303,311,313,317,319,322,339,343,346]]
def costs(ii,vert=False):
 a=np.array([ps[i] for i in ii],float);b=a if not vert else a.transpose(0,2,1,3)
 x=b[:,2:-2,-2];y=b[:,2:-2,1];
 d=np.array([np.mean(abs(t-y)**.8,(1,2)) for t in x]);
 return d
if __name__=='__main__':
 ii=ph+[-i for i in ph]; d=costs(ii);e=costs(ii,True)
 for j,i in enumerate(ph):
  def rank(D):return ' '.join(f'{ii[k]}:{D[j,k]:.1f}' for k in np.argsort(D[j])[:3])
  print(i,rank(d.T),'|',rank(d),'|',rank(e.T),'|',rank(e))
''');exec(open('photo.py').read())