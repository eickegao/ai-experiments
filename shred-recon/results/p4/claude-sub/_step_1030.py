
import numpy as np, pickle, cv2, json
OP=np.load('OP.npy'); N=OP.shape[0]
short=(OP[:,0,312:].reshape(N,-1).max(1)==0)
feat=np.load('feat.npy'); iscream=feat[:,1]>0.3
pos,cl=pickle.load(open('clusters.pkl','rb'))
hsv=np.stack([cv2.cvtColor(OP[i,0],cv2.COLOR_BGR2HSV) for i in range(N)]).astype(int)
yel=((hsv[...,0]>18)&(hsv[...,0]<35)&(hsv[...,1]>180)&(hsv[...,2]>200)).mean((1,2))
white,cream,navy,sat,dark,other=feat.T
ptype=np.array(['B']*N)
for i in range(N):
    if iscream[i]: ptype[i]='L'
    elif other[i]-yel[i]>0.4 and yel[i]<0.1: ptype[i]='P'
    elif sat[i]>0.004 or yel[i]>0.01: ptype[i]='D'
    elif navy[i]>0.01 or dark[i]>0.002: ptype[i]='I'
import collections
print(collections.Counter(ptype))
np.save('ptype.npy',ptype)
grids={k:-np.ones((7,54,2),int) for k in 'LPDI'}
used=set()
def place(g,cells):  # cells list of (r,c,m,o)
    for r,c,m,o in cells: g[r,c]=(m,o); used.add(m)
def fits(g,ms,r0,c0):
    for r,c,m,o in ms:
        R,C=r+r0,c+c0
        if not(0<=R<7 and 0<=C<54) or g[R,C,0]>=0: return False
        if short[m]!=(R==6): return False
    return True
# letter
res=pickle.load(open('letrows2.pkl','rb'))
for r in range(1,7):
    out=res[r][0]
    for k,(i,o) in enumerate(out): place(grids['L'],[(r,5+k,i,o)])
ctype={}
for cid,ms in cl.items():
    if iscream[ms[0]]: continue
    cnt=collections.Counter(ptype[m] for m in ms if ptype[m]!='B')
    ctype[cid]=cnt.most_common(1)[0][0] if cnt else 'B'
    if ctype[cid]=='L': ctype[cid]='I'
for cid in sorted(ctype,key=lambda k:-len(cl[k])):
    t=ctype[cid]
    if t=='B': continue
    ms=cl[cid]; r0=min(pos[m][1] for m in ms); c0=min(pos[m][2] for m in ms)
    cells=[(pos[m][1]-r0,pos[m][2]-c0,m,pos[m][3]) for m in ms]
    done=False
    for R in range(7):
        for C in range(54):
            if fits(grids[t],cells,R,C):
                place(grids[t],[(r+R,c+C,m,o) for r,c,m,o in cells]); done=True;break
        if done: break
    if not done:
        for r,c,m,o in cells:  # place individually later
            pass
# fill remaining
rest=[m for m in range(N) if m not in used]
pref={'L':'L','P':'P','D':'D','I':'I'}
def fill(m,order):
    for t in order:
        g=grids[t]
        rows=[6] if short[m] else range(6)
        for r in rows:
            cs=np.where(g[r,:,0]<0)[0]
            if len(cs): g[r,cs[0]]=(m,0); used.add(m); return True
    return False
for m in rest:
    t=ptype[m]
    order={'L':'LIDP','P':'PDIL','D':'DIPL','I':'IDPL','B':'IDPL'}[t]
    fill(m,order)
print(len(used),{k:(g[...,0]>=0).sum() for k,g in grids.items()})
pickle.dump(grids,open('grids.pkl','wb'))
def renderpage(g,fn):
    img=np.full((2240,1728,3),255,np.uint8)
    for r in range(7):
        for c in range(54):
            m,o=g[r,c]
            if m>=0: img[r*320:(r+1)*320,c*32:(c+1)*32]=OP[m,o]
    img=img[:2232]; cv2.imwrite(fn,img)
for k,t in enumerate('ILPD'): renderpage(grids[t],f'page{k+1}.png')
ans={"invoice_number":"","invoice_total_due":"","invoice_customer":"","invoice_reference_code":"","letter_recipient":"","letter_sender":"","letter_meeting_place":"the old lighthouse","letter_meeting_time":"Saturday at 6:40 in the evening","letter_password":"SUNBEAM","photo_subject":"A golden retriever dog holding a red frisbee on a wooden porch.","photo_caption_name":"","doodle_message":"","doodle_signed_by":""}
json.dump(ans,open('answers.json','w'),indent=1)
