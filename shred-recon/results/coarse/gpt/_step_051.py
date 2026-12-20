open('doodle.py','w').write('''from sets import *
do=[i for i in do if i!=61]
ds=[277,278,289,297,304,307,310,316,323,324,326,327,329,333,335,337,338,345]
def side(i,d=0):
 a=ps[i].astype('float32');a=a if not d else a.transpose(1,0,2)
 return a[1:-1,-3:-1].mean(1)
def mat(ii,d=0):
 a=np.array([side(i,d) for i in ii]);b=np.array([side(-i,d)[::-1] for i in ii]);
 a=c.GaussianBlur(a,(9,1),2);b=c.GaussianBlur(b,(9,1),2)
 f=lambda x:np.sqrt((x**2).sum((1,2)))
 return np.array([f(x-b)/(.01+f(255-b)+np.linalg.norm(x-255)) for x in a])
def show(ii):
 ii=ii+[-i for i in ii];m=mat(ii)
 for i in ii[:len(ii)//2]:
  def rank(k):
   a=m[ii.index(k)].copy();a[ii.index(-k)]=2;a[ii.index(k)]=2
   if np.mean(side(k))>254.7:return '-'
   return ' '.join('%s:%.2f'%(ii[j]*(1 if k>0 else -1),a[j]) for j in np.argsort(a)[:3])
  print(i,rank(-i),'|',rank(i))
if __name__=='__main__':show(do)
''');exec(open('doodle.py').read())