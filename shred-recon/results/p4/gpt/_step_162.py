open('draft.py','w').write('''from dr import *
L=[np.zeros(54,int) for _ in range(7)]
def put(j,k,h):
 assert k>=0 and k+len(h)<=54 and not any(L[j][k:k+len(h)]),(j,k,h)
 L[j][k:k+len(h)]=h
put(0,0,rev(X[2])+X[5][1:])
put(1,5,X[4][:29]+rev(X[4][29:39])+X[4][39:])
put(2,3,X[3][:16]+[-71,933,-1470,-914,625,958]+X[3][16:]+[-24,206,-1276,-1254,876,1020,1501,-956,-1109])
put(3,0,rev(T[18]));put(3,14,msg);put(3,48,[-189]);
put(4,0,X[1][:-1]+[453]);put(4,35,rev(T[11]));put(4,46,chain(53,17,-94))
put(5,0,X[0]);put(5,42,chain(-13,-20));L[6][:]=b

def fill():
 used=set(np.abs(np.concatenate(L)));left=[i for i in upper if i not in used];print('unused',left)
 for i in left:
  p=get(i);m=p[:,:,1]<185
  if (m[3].sum()>23 and m[8].sum()==0) or (m[-4].sum()>23 and m[-9].sum()==0):put(3,np.where(L[3]==0)[0][0],[i if m[-4].sum()>0 else -i]);continue
  if m[0].sum()>16 and m[1:319].sum()<6:put(4,np.where(L[4]==0)[0][0],[i]);continue
  if m[-1].sum()>16 and m[1:319].sum()<6:put(4,np.where(L[4]==0)[0][0],[-i]);continue
 for j,h in enumerate(L):print(j,np.where(h==0)[0]);
 used=set(np.abs(np.concatenate(L)));left=[i for i in upper if i not in used];print('unused',left);show(left,'left',20)
 save(4,L);cv2.imwrite('prev4.png',cv2.resize(cv2.imread('page4.png'),(1166,1506),interpolation=cv2.INTER_AREA))
if __name__=='__main__':fill()
''');exec(open('draft.py').read())