open('extract.py','a').write('''out=[];lens=[]
for (x,y),(w,h),theta in rects:
 x=round(x-.5)+.5;y=round(y-.5)+.5
 ang=np.deg2rad(theta-(90 if w>h else 0));co=np.cos(ang);si=np.sin(ang);n=312 if max(w,h)<316 else 320
 Y,X=np.mgrid[:n,:32].astype('f');Y-=(n-1)/2;X-=15.5
 xx=(x+X*co-Y*si).astype('f');yy=(y+X*si+Y*co).astype('f');
 q=cv2.remap(a,xx,yy,cv2.INTER_CUBIC)
 for i,j in [(0,1),(-1,-2)]:
  q[:,i]=cv2.remap(a,xx[:,i:i+1] if i==0 else xx[:,-1:],yy[:,i:i+1] if i==0 else yy[:,-1:],cv2.INTER_NEAREST)[:,0]
  q[i]=q[j]
 out.append(np.pad(q,((0,320-n),(0,0),(0,0)),mode='edge'));lens.append(n)
np.savez('p.npz',p=out,n=lens)
''');exec(open('extract.py').read().replace('][:30]','][:0]'))