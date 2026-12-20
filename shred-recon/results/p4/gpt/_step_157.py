from dr import *;s=row(X[4]);cv2.imwrite('face.png',s[:,768:1376]);print('endpoints',[(x, np.mean(np.where(s[:,x,2]<100))) for x in range(960,1248,10)]);print('top')
for i in T[1]:
 print(i,[(x,np.where(get(i)[:,x,1]<235)[0][0] if (get(i)[:,x,1]<235).any() else None) for x in [2,15,29]])