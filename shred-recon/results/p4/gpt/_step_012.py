open('common.py','a').write('''ids=np.arange(1,len(P)+1)
med=np.median(P[:,::6,::5],axis=(1,2)).astype(int);letter=ids[(med==[238,248,255]).all(axis=1)];other=np.setdiff1d(ids,letter)
''');from common import *; print(len(letter));
nu=np.array([len(np.unique(p[::3,::2].reshape(-1,3),axis=0)) for p in P]);np.save('nu.npy',nu);print(np.percentile(nu[other-1],np.arange(0,101,5)));print([(i,nu[i-1]) for i in range(1,100)]);f=other[nu[other-1]>500]; print(len(f));show(f,'photo',40,.62)