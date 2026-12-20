
import numpy as np, cv2, pickle, time
t0=time.time()
im=cv2.imread('tray.png')
hsv=cv2.cvtColor(im,cv2.COLOR_BGR2HSV)
H,S,V=hsv[...,0],hsv[...,1],hsv[...,2]
bg=((H>=10)&(H<=21)&(S>95)&(S<185)&(V>50))
m=(~bg).astype(np.uint8)
m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((5,5),np.uint8))
n,lab,st,cen=cv2.connectedComponentsWithStats(m)
print(n, time.time()-t0)
gray=cv2.GaussianBlur(cv2.cvtColor(im,cv2.COLOR_BGR2GRAY),(0,0),1.5).astype(np.float32)
gx=cv2.Sobel(gray,cv2.CV_32F,1,0);gy=cv2.Sobel(gray,cv2.CV_32F,0,1)
gm=np.sqrt(gx*gx+gy*gy)
rects=[]  # (cx,cy,ux,uy,L) u = unit along long axis
frags=[]
def rectinfo(pts):
    (cx,cy),(rw,rh),ang=cv2.minAreaRect(pts)
    a=np.deg2rad(ang)
    if rw>=rh: u=np.array([np.cos(a),np.sin(a)]);L,W=rw,rh
    else: u=np.array([-np.sin(a),np.cos(a)]);L,W=rh,rw
    return np.array([cx,cy]),u,L,W
big=[]
for i in range(1,n):
    a=st[i,4]
    if a<300: continue
    x,y,w,h=st[i,:4]
    pts=cv2.findNonZero((lab[y:y+h,x:x+w]==i).astype(np.uint8)).reshape(-1,2)+[x,y]
    c,u,L,W=rectinfo(pts)
    if 302<L<328 and 27<W<37.5 and a>0.8*L*W:
        rects.append((c,u,320 if L>316.5 else 312,L,W))
    elif a>12500: big.append((i,a,L,W))
    else: frags.append(dict(pts=pts,c=c,u=u,L=L,W=W,a=a))
print(len(rects),len(frags),len(big),big)
Ls=np.array([r[3] for r in rects]);Ws=np.array([r[4] for r in rects])
print(np.percentile(Ls,[1,10,50,90,99]),np.percentile(Ws,[1,10,50,90,99]), (Ls<316.5).sum())
print(np.histogram(Ls,bins=np.arange(302,329,2)))
def perim_score(c,u,L):
    v=np.array([-u[1],u[0]])
    s=np.linspace(-L/2,L/2,80);w=np.linspace(-16,16,12)
    P=[c+s[:,None]*u+16*v, c+s[:,None]*u-16*v, c+L/2*u+w[:,None]*v, c-L/2*u+w[:,None]*v]
    tot=0
    for k,p in enumerate(P):
        xi=np.clip(p[:,0].round().astype(int),0,im.shape[1]-1);yi=np.clip(p[:,1].round().astype(int),0,im.shape[0]-1)
        tot+=gm[yi,xi].mean()*(1 if k<2 else 3)
    return tot
frags.sort(key=lambda f:-f['a'])
used=[False]*len(frags)
nf=0
for i,f in enumerate(frags):
    if used[i]: continue
    if not(f['L']>=50 and 24<f['W']<38): continue
    used[i]=True
    c,u=f['c'],f['u'];v=np.array([-u[1],u[0]])
    pts=[f['pts']]
    cands=[]
    for j,g in enumerate(frags):
        if used[j]: continue
        d=g['pts']-c
        if np.abs(d@v).max()<19 and np.abs(d@u).max()<330: cands.append((np.abs((g['c']-c)@u),j))
    for _,j in sorted(cands):
        allp=np.vstack(pts+[frags[j]['pts']])
        t=(allp-c)@u
        if t.max()-t.min()<=326:
            pts.append(frags[j]['pts']);used[j]=True
    allp=np.vstack(pts)
    if len(pts)>1 and f['L']<200:
        pass
    t=(allp-c)@u; lo,hi=t.min(),t.max()
    perp=np.median((allp-c)@v)
    c2=c+perp*v*0  # keep
    best=None
    for L in (320,312):
        if hi-lo>L+4: continue
        for s0 in np.arange(min(hi-L,lo)-0, max(hi-L,lo)+0.01,1.0):
            cc=c+(s0+L/2)*u
            sc=perim_score(cc,u,L)
            if best is None or sc>best[0]: best=(sc,cc,L)
    if best is None: continue
    rects.append((best[1],u,best[2],hi-lo,f['W']));nf+=1
print('from frags',nf,'total',len(rects),'unused frag',sum(1 for k in range(len(frags)) if not used[k]), time.time()-t0)
pieces=[];meta=[]
for c,u,L,_,_ in rects:
    v=np.array([-u[1],u[0]])
    # dest (x,y)-> src = c + (x-15.5)*v + (y-(L-1)/2)*u
    M=np.array([[v[0],u[0],c[0]-15.5*v[0]-(L-1)/2*u[0]],[v[1],u[1],c[1]-15.5*v[1]-(L-1)/2*u[1]]])
    p=cv2.warpAffine(im,M,(32,L),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE)
    pieces.append(p);meta.append((c[0],c[1],u[0],u[1],L))
pickle.dump((pieces,meta),open('pieces.pkl','wb'))
# contact sheet of first 300 + frag-derived last
sheet=np.full((330*4,34*120,3),128,np.uint8)
idx=list(range(240))+list(range(len(pieces)-240,len(pieces)))
for k,i in enumerate(idx):
    r,cc=divmod(k,120);p=pieces[i];sheet[r*330:r*330+p.shape[0],cc*34:cc*34+32]=p
cv2.imwrite('sheet.png',sheet)
# coverage image: draw rects on downscaled
sm=cv2.resize(im,None,fx=0.25,fy=0.25)
for c,u,L,_,_ in rects:
    v=np.array([-u[1],u[0]])
    box=np.array([c+L/2*u+16*v,c+L/2*u-16*v,c-L/2*u-16*v,c-L/2*u+16*v])/4
    cv2.fillPoly(sm,[box.astype(np.int32)],(255,0,255))
cv2.imwrite('cover.png',sm)
