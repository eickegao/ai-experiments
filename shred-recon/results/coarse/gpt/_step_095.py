import cv2 as c,numpy as np
for i in range(1,5):
 a=c.imread(f'page{i}.png');b=c.imread(f'better{i}.png');dif=c.absdiff(a,b);j=dif.max(2);print(i,dif.mean(),np.percentile(j,[99,99.9,99.99,100]),(j>64).sum(),np.argwhere(j>100)[:10]);c.imwrite(f'diff{i}.jpg',c.resize(np.minimum(dif.astype(float)*6,255).astype('uint8'),(864,1116)))