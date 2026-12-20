s=open('invert.py').read().split('def solve')[1].split(' s=B@')[0];s='from invert import *\nfrom render import pages\ndef matobs'+s+' return A,b\n';s+='''pal=np.array([[255,255,255],[10,214,255],[3,183,255],[143,157,42],[70,57,230],[83,70,38],[255,134,58],[34,34,34],[236,56,131],[7,86,251],[97,162,244]])
from scipy.spatial import cKDTree as KD
rec=pickle.load(open('new','rb'))
''';open('quality.py','w').write(s);exec(s);print(s[:900]);
for i in [5,19,27,93,166,169,160,26,7,297,316,173,12,172,204,226,104]:
 if i not in rec:continue
 A,b=matobs(i);z=rec[i].reshape(-1,3);d,k=KD(pal).query(z);p=pal[k].astype('float32');u=np.clip(A@p,0,255)-b;print(i,np.round([np.mean(abs(u)),np.std(u),np.max(abs(u)),(abs(u).max(1)>4).sum(),(abs(u).max(1)>20).sum()],2))