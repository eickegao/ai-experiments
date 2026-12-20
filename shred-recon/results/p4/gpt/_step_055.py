from tryl import *
for j in [0,1,2,3,4,5,6]:
 l=flats[j];p=letterink(np.array([get(i) for i in l]));d=tm(p);d+=1e3*np.eye(len(p));print(j,'blank left/right',np.where(p[:,:,0].sum(1)<.4)[0],np.where(p[:,:,-1].sum(1)<.4)[0]);
 if j in [0,4,5]:
  for k in range(len(l)):
   print(k,[(int(q),round(float(d[k,q]),1)) for q in d[k].argsort()[:4]])
