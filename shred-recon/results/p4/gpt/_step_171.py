open('warp.py','w').write('''from common import *
rects=np.load('rr.npy');tray=cv2.imread('tray.png')
def geom(i):
 x,y,w,h,theta=rects[abs(i)-1];x=round(x-.5)+.5;y=round(y-.5)+.5
 ang=np.deg2rad(theta-(90 if w>h else 0))+(np.pi if i<0 else 0);n=N[abs(i)-1];return x,y,ang,n
def coord(i,d=2):
 x,y,ang,n=geom(i);c=np.cos(ang);s=np.sin(ang);W=round(16*abs(c)+abs(s)*n/2+d);H=round(16*abs(s)+abs(c)*n/2+d);yy,xx=np.ogrid[-H+.5:H,-W+.5:W];u=xx*c+yy*s;v=yy*c-xx*s;im=tray[round(y-H+.5):round(y+H+.5),round(x-W+.5):round(x+W+.5)];return u,v,im,n

def angle(i):
 u,v,im,n=coord(i);x=abs(u)-16;y=abs(v)-n/2;
 near=(abs(x)<.9)&(y<-.05)|(abs(y)<.15)&(x<-.05);idx=np.where(near);m=im[idx].astype(int);b,g,r=m.T;d=r-b;e=g-b;fg=(d<52)|(d>99)|(np.abs(e-d*.49)>1.5)
 sel=(x[idx]>y[idx]);uu=u[idx];vv=v[idx];w=np.maximum(x[idx],y[idx]);a=np.where(sel,np.sign(uu)*vv,-np.sign(vv)*uu);crit=-w/a;
 # if a<0 then foreground at larger angles
 larger=(a<0)==fg;ix=crit.argsort();sc=np.cumsum(np.where(larger[ix],1,-1));mx=sc.max();good=np.where(sc==mx)[0];delta=np.mean((crit[ix[good]]+crit[ix[np.minimum(good+1,len(sc)-1)]])/2)
 return delta,int(larger.sum()-mx),float(np.ptp(crit[ix[good]]))
def sample(i):
 u,v,im,n=coord(i);ok=(abs(v-112.9)<2.55)&(abs(u)<14);a=np.c_[u[ok],v[ok],im[ok][:,1]];print(i,geom(i),angle(i));print(np.round(a[a[:,1].argsort()][::3],3))
if __name__=='__main__':
 sample(10);sample(101);sample(-250)
''');exec(open('warp.py').read())