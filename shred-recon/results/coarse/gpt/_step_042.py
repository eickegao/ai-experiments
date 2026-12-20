open('letter.py','w').write('''from sets import *
L=[[],[],[],[],[],[]];offs=[320,16,64,24,72]
for i in letter:
 for j in [i,-i]:
  z=ps[j].astype(float);v=(abs(z-[232,213,200]).sum(2)<20).sum(1);v[:1]=v[-1:]=0
  if v.max()>10:
   m=np.where(v>10)[0][0]
   if m in offs:
    L[offs.index(m)].append(j);break
 else:L[5].append(i)
if __name__=='__main__':
 print(L);grid(sum([a+[0]*(18-len(a)) for a in L[:4]],[]),18,72,'lg.png');grid(L[4]+L[5],18,80,'lg2.png')
''');exec(open('letter.py').read())