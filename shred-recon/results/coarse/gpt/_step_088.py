import os;print(sorted(os.listdir('.')));from collections import Counter;from util import *
for i in range(1,5):
 im=c.imread('page%d.png'%i);print(i,im.shape,Counter(map(tuple,im[::9,::9].reshape(-1,3).tolist())).most_common(10))