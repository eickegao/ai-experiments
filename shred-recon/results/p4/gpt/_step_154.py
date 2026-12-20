from dr import *;print('topbar')
for i in X[3][16:]+[-914,625,958,933,-1470,-71,-24,206,-1276]:print(i,edges([i])[:3]);print('')
cv2.imwrite('band.png',np.vstack([row(X[4][12:24]),row([1433,-71,933,-1470,-914,625,958,-799,1116,80,5,-672])]))