open('inv.py','w').write('''from classi import *
false=[220,264,272,303,396,513,517,899,992,998];
doodle=[i for i in doo if i not in false];R=[[] for _ in range(7)];U=[]
for i in inv+gray+shade+false+header:
 p=get(i);b,g,r=p.astype(int).transpose(2,0,1);
 if (np.max(abs(p.astype(int)-[83,70,38]),axis=2)<8).sum()>15 or ((abs(b-34)<4)&(abs(r-34)<4)).sum()>250:
  doodle.append(i);continue
 if i in header:R[0].append(i if g[0].mean()<200 else -i);continue
 if N[i-1]==312:R[6].append(i if np.argmin(g.mean(1))<156 else -i);continue
 if (abs(g[272]-203)<25).sum()>5:R[2].append(i);continue
 if (abs(g[47]-203)<25).sum()>5:R[2].append(-i);continue
 if (abs(g[48]-203)<25).sum()>5:R[3].append(i);continue
 if (abs(g[271]-203)<25).sum()>5:R[3].append(-i);continue
 if (abs(g[16]-203)<25).sum()>5:R[4].append(i);continue
 if (abs(g[303]-203)<25).sum()>5:R[4].append(-i);continue
 U.append(i)
if __name__=='__main__':
 print([len(r) for r in R],len(U),len(doodle));print([i for i in doodle if i not in doo]);show(U,'uu',25)
 for j in [0,2,3,4,6]:show(R[j],'ii'+str(j),27)
''');exec(open('inv.py').read())