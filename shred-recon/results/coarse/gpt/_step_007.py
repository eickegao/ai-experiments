s=open('extract.py').read().split('print')[0]+'''print(sum(good(r) and max(r[1])<350 for r in rs));
for i,r0 in enumerate(rs):
 if good(r0):c.fillConvexPoly(a,np.int32(c.boxPoints(r0)),(100,100,100))
 elif i<365:c.putText(a,str(i),tuple(map(int,r0[0])),0,2,(0,255,0),6)
c.imwrite('rem.jpg',c.resize(a,(1560,1560)))
import pickle;pickle.dump(rs,open('rs','wb'))''';exec(s)