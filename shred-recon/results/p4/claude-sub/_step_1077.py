
import numpy as np, pickle, cv2
OP=np.load('OP.npy')
red=pickle.load(open('letred.pkl','rb'))
for part,rs in (('a',(1,2,3)),('b',(4,5,6))):
    img=np.full((3*340,44*32,3),255,np.uint8)
    for n,r in enumerate(rs):
        ch,k=red[r]
        for idx,(i,o) in enumerate(ch):
            img[n*340+20:n*340+340,idx*32:(idx+1)*32]=OP[i,o]
            cv2.putText(img,str(idx),(idx*32+3,n*340+14),cv2.FONT_HERSHEY_SIMPLEX,0.42,(0,0,255),1)
            cv2.line(img,(idx*32,n*340),(idx*32,n*340+19),(0,0,0),1)
    cv2.imwrite(f'lr{part}.png',img)
