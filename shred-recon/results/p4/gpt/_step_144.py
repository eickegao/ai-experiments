open('djoin.py','w').write('''from analysisd import *
U=[(j,t) for j,t in enumerate(T)]+[(-j if j else -100,rev(t)) for j,t in enumerate(T)]
def prjoin():
 l=upper+[-i for i in upper];d=dists(l);ix={i:k for k,i in enumerate(l)}
 for j,t in U:
  if j not in [1,-1,2,-2,3,-3,4,-4,5,-5,6,-6,7,-7,8,-8,10,-10,11,-11,12,-12,15,-15,16,-16,17,-17,18,-18,19,-19,20,-20,22,-22,23,-23,24,-24,25,-25,26,-26,28,-28,29,-29,30,-30,32,-32,66,-66,94,-94]:continue
  a=ix[t[-1]];top=sorted([(round(float(d[a,ix[u[0]]]),1),k) for k,u in U if abs(j)!=abs(k)])[:4];print(j,top)
if __name__=='__main__':prjoin()
''');exec(open('djoin.py').read())