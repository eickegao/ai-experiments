open('make.py','w').write('''import cv2 as c,numpy as np,pickle
rs=pickle.load(open('rs','rb'));a=c.imread('tray.png')
ps={}; bad=[]
def crop(p,t,h,w=96):
 v=np.array([np.cos(t),np.sin(t)]);u=np.array([v[1],-v[0]])
 M=np.stack([u,v,p-u*(w-1)/2-v*(h-1)/2],1)
 return c.warpAffine(a,M,(w,h),flags=c.INTER_CUBIC|c.WARP_INVERSE_MAP)
for i in list(range(354))+[356,358,359,360,361,362]:
 p,(x,y),t=rs[i];t=np.deg2rad(t+90*(x<y));h=312 if 276<=i<348 else 480
 v=np.array([np.cos(t),np.sin(t)]);u=np.array([v[1],-v[0]])
 if i==362:p=(6020.5,871.5);t=np.deg2rad(71.8)
 elif i==359:p=p+22*u
 elif max(x,y)<h-2:
  z=crop(p,t,960).astype(float);g=np.abs(np.diff(z[:,5:-5],axis=0)).mean((1,2));m=(480-max(x,y))/2
  offsets=np.arange(-int(m+4),int(m+5));score=sum(g[479+offsets+d] for d in [-240,240]); k=offsets[score.argmax()]; print(i,round(m),k,score.max().round(1));p=p+v*k
 p=np.floor(p)+.5
 ps[len(ps)+1]=crop(p,t,h)
 if i>=348 or i in (262,267,270,271,272,273,274):bad.append(crop(p,t,510,120))
c.imwrite('bad.jpg',np.vstack([np.hstack(bad[:10]),np.hstack(bad[10:]+[bad[0]])]));pickle.dump(ps,open('ps','wb'))
''');exec(open('make.py').read())