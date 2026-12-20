open('let.py','w').write('''from chain import *
ls=[[] for _ in range(7)];un=[]
for i in map(int,letter):
 p=get(i).astype(float);a=(np.linalg.norm(p-[232,214,201],axis=2)<24).sum(1)
 score,j,s=max((a[(np.arange(len(a)) if s==1 else np.arange(len(a))[::-1])%88==((j*32-32)%88+k)%88].sum(),j,s) for j in (range(1,6) if len(a)==320 else [6]) for s in [-1,1] for k in [0,1]);
 if score<3:un.append(i);continue
 ls[j].append(s*i)
for j,l in enumerate(ls):
 print(j,len(l))
 for i in l:
  p=get(i).astype(float);b=(np.linalg.norm(p-[232,214,201],axis=2)<23).sum(0);ink=(p[:,:,2]<150).sum();
  if (b==0).sum()>5 or (np.median(p[:,:,1],axis=0)<230).any():print(i,ink,''.join(str(x) for x in b))
print('un',len(un));print([i for i in un if (get(i)[:,:,2]<150).sum()]);
''');exec(open('let.py').read());show([i for i in un if (get(i)[:,:,2]<150).sum()]);