from groups import *;print('blank312',[(i,nu[i-1],get(i).min()) for i in blank if N[i-1]==312]);print('bottom all',len(bottom));print('counts',len(np.load('phids.npy')),len(letter),sum(map(len,R)),len(Doo),len(blank));
print('orange verts')
for t in [B[1],B[2],rev(B[0]),T[22],T[25],T[30]]:
 for i in t:
  p=get(i);c=np.linalg.norm(p-[7,86,251],axis=2)<75
  if c.any():print(i,len(p),[(j,int(c[j].sum())) for j in [0,1,-1,-2] if c[j].any()]);
show([i for i in Doo if (np.sum(np.max(get(i),axis=2)<80)>60) and border(i)==''],'black',30,.8)