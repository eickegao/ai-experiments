from groups import *;cv2.imwrite('mm.png',row(chain(27,21,51,48,-9,-14,31)));print('black coverage')
for k in [0,8,304,319]:
 xx=[]
 for i in upper:
  p=get(i);c=((p[k,:,:].max(1)<120)).sum();
  if c>=4:xx.append((i,int(c)))
 print(k,len(xx),xx)
print('orange')
for i in Doo:
 p=get(i);c=np.linalg.norm(p-[7,86,251],axis=2)<75
 if c.sum()>0:print(i,int(c.sum()),int(c[0].sum()),int(c[-1].sum()),int(np.where(c)[0].min()),int(np.where(c)[0].max()))