s=open('tryl.py').read().replace('16,17,0,25','16,17,23,0,25').replace('27,21,23','27,21');open('tryl.py','w').write(s);exec(s);print(orders[4]);
for k,i in enumerate(flats[5]):
 a=get(i)[0,:,2].astype(float);b=np.array([get(t)[-1,:,2] for t in rows[4]],float);d=np.abs(b-a).sum(1)/200;print(k,[(int(h),round(float(d[h]),1)) for h in d.argsort()[:4]])
