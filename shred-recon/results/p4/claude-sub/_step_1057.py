
import numpy as np, pickle, cv2
from solver import solve
OP=np.load('OP.npy')
rows=pickle.load(open('ansrows.pkl','rb'))
res,rm,rs=pickle.load(open('solved.pkl','rb'))
ims=[]
sol=[]
for k,r in enumerate(rows):
    s=solve(r,allow_flip=True,iters=10); sol.append(s)
    img=np.full((320,1000,3),120,np.uint8)
    for j,(i,o) in enumerate(s[:31]): img[:,j*32:(j+1)*32]=OP[i,o]
    ims.append(img)
pickle.dump(sol,open('anssol.pkl','wb'))
cv2.imwrite('ansall.png',np.vstack(ims))
# doodle signature: pieces near 'Ju'
img=np.full((320,len(rs)*32,3),120,np.uint8)
for j,(i,o) in enumerate(rs): img[:,j*32:(j+1)*32]=OP[i,o]
cv2.imwrite('sigrow.png',img); print(img.shape)
