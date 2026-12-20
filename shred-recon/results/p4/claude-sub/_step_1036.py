
import numpy as np, pickle, cv2
OP=np.load('OP.npy')
res=pickle.load(open('letrows2.pkl','rb'))
img=np.full((6*320,44*32,3),200,np.uint8)
for r in range(1,7):
    for k,(i,o) in enumerate(res[r][0]):
        img[(r-1)*320:r*320,k*32:(k+1)*32]=OP[i,o]
        if r in(1,5,6): cv2.putText(img,str(k),(k*32+2,(r-1)*320+14),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,0,255),1)
cv2.imwrite('let2.png',img)
