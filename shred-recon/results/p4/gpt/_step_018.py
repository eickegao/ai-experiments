open('photo.py','w').write('''from common import *
nu=np.load('nu.npy');f=np.r_[other[nu[other-1]>500],957,1053,1291];print(len(f));
for i in f:
 p=get(i);w=(p.min(axis=(1,2))>250);xx=(p.min(axis=(0,2))>250)
 if w.sum()>1 or xx.sum()>1:print(i,int(w.sum()),int(xx.sum()),'fl' if w[-1] else '')
''');exec(open('photo.py').read())