
import numpy as np, pickle, cv2
OP=np.load('OP.npy')
out=pickle.load(open('invgroups.pkl','rb'))
def strip(gl,fn):
    tiles=[]
    for gi in gl:
        for k,(i,o) in enumerate(out[gi]):
            t=np.full((650,38,3),90,np.uint8)
            t[0:320,3:35]=OP[i,o]; t[330:650,3:35]=OP[i,1-o]
            cv2.putText(t,str(k),(4,328),cv2.FONT_HERSHEY_SIMPLEX,0.35,(0,255,255),1)
            tiles.append(t)
        tiles.append(np.full((650,20,3),0,np.uint8))
    img=np.hstack(tiles); cv2.imwrite(fn,cv2.resize(img,None,fx=1.6,fy=1.6)); print(img.shape)
strip([10,12,14],'sA.png'); strip([8,9,13],'sB.png')
