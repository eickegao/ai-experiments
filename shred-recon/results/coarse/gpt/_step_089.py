from collections import Counter;import cv2 as c,numpy as np
for i in [2,3,4]:
 im=c.imread(f'page{i}.png');col=Counter(map(tuple,im[::4,::5].reshape(-1,3).tolist()));pal=[]
 for b,n in col.most_common(600):
  if n<12:break
  if all(np.max(abs(np.array(b)-p))>10 for p in pal):pal.append(b);print(b,n)
 print('-----')