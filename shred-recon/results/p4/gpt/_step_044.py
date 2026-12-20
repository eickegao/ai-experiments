open('let_work.py','w').write('''from let import *
from text import *
groups=[arrange(l) for l in inks];flats=[sum(g,[]) for g in groups]
def strip(ids,j):
 parts=[]
 for k,i in enumerate(ids):
  p=get(i);a=np.full((363,40,3),190,np.uint8);a[40:40+len(p),4:36]=p;cv2.putText(a,str(i),(0,32),0,.4,(0,0,0));cv2.putText(a,str(k),(5,15),0,.48,(200,0,0));parts.append(a)
 cv2.imwrite('tt'+str(j)+'.png',np.hstack(parts))
if __name__=='__main__':
 for j,l in enumerate(flats):strip(l,j)
''');exec(open('let_work.py').read())