from photo import *;ii=ph+[-i for i in ph];d=costs(ii)
for i in [-117,10,-107,74,113,65]: print(i,[(ii[k],round(float(d[ii.index(i),k]),2)) for k in np.argsort(d[ii.index(i)])[:4]])
grid([i for i in short if i not in letter],18,84,'short.png',312)