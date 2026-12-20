open('ph.py','w').write('''from chain import *
from scipy.optimize import linear_sum_assignment as lsa
f=photo;F=np.r_[f,-f];D=np.load('phD.npy');rr,hh=join(list(map(int,F)),D,cut=.08,lim=2.8)
rows=[rr[4],rev(rr[0][:38]),rev(rr[0][-38:]),rr[1],rev(rr[3]),rr[2]]
side=[260,482,498,584,613,667,762,766,880,993,1053,1291]
for r in rows:
 for l in [r,rev(r)]:
  dist,i=min((np.abs(get(l[-1])[:,-1].astype(float)-get(i)[:,0]).mean(),i) for i in side+[-i for i in side]);print(round(dist,1),i,end='; ')
  if l is r:r.append(i)
  else:r.insert(0,-i)
 print()
bot=[j for i in rest[N[rest-1]==312] for j in [int(i),-int(i)] if np.mean(get(j)[:6])<250 and np.mean(get(j)[10:15])>252];print(len(bot),bot)
prev=np.array([get(i)[-1] for i in rows[-1]],float);next=np.array([get(i)[0] for i in bot]);d=np.mean(np.log(1+((prev[:,None]-next)/5)**2),axis=(2,3));a,b=lsa(d);last=np.zeros(40,int);last[a]=np.array(bot)[b];print(last);rows.append(list(last));save(1,[[0]*7+r for r in rows]);cv2.imwrite('caption.png',row(last))
''');exec(open('ph.py').read())