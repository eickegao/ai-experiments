open('analysisd.py','w').write('''from groups import *
b=rev(B[2])+[1162]+B[1]+rev(B[0]);b.insert(21,0);bottomrow=b
msg=chain(27,21,51,48,-9,-14,31)
colors=np.array([[255,255,255],[10,214,255],[3,183,255],[143,157,42],[255,134,58],[236,56,131],[34,34,34],[83,70,38],[7,86,251],[97,162,244],[70,57,230]])
names=' SYGBTKNOPR'
def runs(p):
 q=np.argmin(np.linalg.norm(p[:,None].astype(float)-colors,axis=2),axis=1);return [(names[q[t[0]]],int(t[0]),len(t)) for t in np.split(np.arange(len(q)),np.where(q[1:]!=q[:-1])[0]+1) if q[t[0]]!=0 and len(t)>1]
def edges(ll):
 p=row(ll);return [runs(r) for r in [p[:,0],p[:,-1],p[0],p[-1]]]
if __name__=='__main__':
 for j,l in enumerate(T+[b]):
  if j in [9,14,21,27,31,48,51]:continue
  out=[' '.join(str(c)+str(x)+'/'+str(y) for c,x,y in r) for r in edges(l)]
  print(j,len(l),' | '.join(out))
''');exec(open('analysisd.py').read())