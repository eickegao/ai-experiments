open('invwork.py','w').write('''from inv2 import *
from text import *
R[4].append(-258);doodle.remove(258)
R[1]=[413,483,972,1179,-386,-398,-438,-588,-669,-1376,-1408,-359,-380,419,538,609,674,761,-780,900,1034,-1224,1273,1289,-1350,1413]
for i in U:
 if i in np.abs(R[1]):continue
 p=get(i); yy=np.where(p[:,:,1]<180)[0]
 if i in [517,71,1470] or yy.min()>310 or yy.max()<10:doodle.append(i);continue
 if i in [183,1075,307]:R[5].append(i)
 elif i in [45,568]:R[5].append(-i)
 elif yy.min()>250:R[5].append(i if yy.min()<265 or i in [306,516,969,1320,1348,1016] else -i)
 elif yy.min()<30:R[5].append(i)
 else:R[5].append(-i)
R[5]=[-i if abs(i) in [899,396] else i for i in R[5]]
def ink(p):return np.clip((192.-p[:,:,:,1])/188,0,1)
def topink(p):return np.clip((p[:,:,:,1].astype('f')-85)/170,0,1)[:,:258]
def footer(p):
 a=np.clip((248.-p[:,:,:,1])/150,0,1);a[:,117:150]=0;return a
def sortinv(j,cut=.1):
 l=R[j];p=np.array([get(i) for i in l]);a=({0:topink,6:footer}.get(j,ink))(p);L=[i for i,u in zip(l,a) if u.sum()>2];D=tm(({0:topink,6:footer}.get(j,ink))(np.array([get(i) for i in L])));rr,hh=join(L,D,False,cut=cut);return rr
if __name__=='__main__':
 print(list(map(len,R)),len(doodle));show(R[1],'ir1',26);show(R[5],'ir5',23);groups=[sortinv(j) for j in range(7)];splitshow(groups,'ivtry',48,.95)
''');exec(open('invwork.py').read())