open('build.py','w').write('''import numpy as np
allids=np.zeros((4,7,54),int)
pp={};exec(open('ph.py').read().split(';save(1')[0],pp);allids[0,:6,7:47]=pp['rows'];allids[0,6,5:47]=pp['last']
pp={'allids':allids};exec(open('lefinal.py').read().split('cv2.imwrite')[0].replace('if i:out[','if i:allids[1,j,k]=i;out['),pp)
pp={'allids':allids};exec(open('ifinal.py').read().split('cv2.imwrite')[0].replace('print(j,free)','allids[2,j]=a'),pp)
pp={'__name__':'a'};exec(open('draf2.py').read().split(' save(4,')[0]+'\\nfill()',pp);allids[3]=pp['L']
from common import *
for j in range(4):print(j,(allids[j]!=0).sum(),len(set(np.abs(allids[j].ravel()))))
print(len(set(np.abs(allids.ravel()))),len(allids[allids!=0]));print('all duplicates',[(i,np.where(abs(allids)==i)) for i in ids if np.sum(abs(allids)==i)>1]);
unused=np.setdiff1d(ids,np.abs(allids));print('unused ink',[(i,get(i).min()) for i in unused if get(i).min()<228]);
for j in [1,0,2,3]:
 for y in range(7):
  for col in range(54):
   if not allids[j,y,col]:
    i=next(i for i in unused if (N[i-1]==312)==(y==6) and (i in letter)==(j==1));allids[j,y,col]=i;unused=unused[unused!=i]
np.save('index.npy',allids)
''');exec(open('build.py').read())