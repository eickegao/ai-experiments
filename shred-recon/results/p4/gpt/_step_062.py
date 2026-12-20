from tryl import *
for j in [1,4]:
 for k,i in enumerate(flats[j]):
  a=get(i)[-1,:,2].astype(float);b=np.array([get(t)[0,:,2] for t in flats[j+1]],float);d=np.abs(b-a).sum(1)/200
  print(k, 'blank' if min(a)>150 else [(int(h),round(float(d[h]),1)) for h in d.argsort()[:3]])