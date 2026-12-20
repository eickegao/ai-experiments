
import numpy as np, cv2, pickle, time
t0=time.time()
OP=np.load('OP.npy'); N=OP.shape[0]
short=(OP[:,0,312:].reshape(N,-1).max(1)==0)
edges,edges2=pickle.load(open('edges.pkl','rb'))
pos={i:(i,0,0,0) for i in range(N)}
cl={i:[i] for i in range(N)}
def try_merge(a,oa,b,ob,dr,dc):
    ca,ra,cca,coa=pos[a]; cb,rb,ccb,cob=pos[b]
    if ca==cb: return False
    if coa==oa: tr,tc,to=ra+dr,cca+dc,ob
    else: tr,tc,to=ra-dr,cca-dc,1-ob
    flip = cob!=to
    new={}
    for m in cl[cb]:
        _,r,c,o=pos[m]
        if flip: r,c,o=-r,-c,1-o
        new[m]=(r,c,o)
    r0,c0,_=new[b]; sr,sc=tr-r0,tc-c0
    occ={(pos[m][1],pos[m][2]) for m in cl[ca]}
    allp=[(pos[m][1],pos[m][2],m) for m in cl[ca]]
    for m in new:
        r,c,o=new[m]; r+=sr;c+=sc; new[m]=(r,c,o)
        if (r,c) in occ: return False
        allp.append((r,c,m))
    rs=[p[0] for p in allp]; cs=[p[1] for p in allp]
    if max(rs)-min(rs)>6 or max(cs)-min(cs)>53: return False
    shr=[p[0] for p in allp if short[p[2]]]
    if shr:
        if min(shr)!=max(rs): return False
        if any((p[0]==max(rs)) and not short[p[2]] for p in allp): return False
    for m in new:
        pos[m]=(ca,)+new[m]; cl[ca].append(m)
    del cl[cb]; return True
nm=0
for cost,ratio,typ,a,b in edges:
    if cost>25: break
    if typ=='V' and ratio>0.6: continue
    nm+=try_merge(a//2,a%2,b//2,b%2,*((0,1) if typ=='H' else (1,0)))
print(nm,len(cl))
pickle.dump((pos,cl),open('clusters1.pkl','wb'))
for cost,ratio,typ,a,b in edges2:
    if pos[a//2][0]==pos[b//2][0]: continue
    nm+=try_merge(a//2,a%2,b//2,b%2,0,1)
sizes=sorted([len(v) for v in cl.values()],reverse=True)
print(nm,len(cl),sizes[:60],time.time()-t0)
pickle.dump((pos,cl),open('clusters.pkl','wb'))
def render(cid):
    ms=cl[cid]; rs=[pos[m][1] for m in ms]; cs=[pos[m][2] for m in ms]
    r0,c0=min(rs),min(cs)
    img=np.full(((max(rs)-r0+1)*320,(max(cs)-c0+1)*32,3),(180,120,200),np.uint8)
    for m in ms:
        _,r,c,o=pos[m]; img[(r-r0)*320:(r-r0+1)*320,(c-c0)*32:(c-c0+1)*32]=OP[m,o]
    return img
order=sorted(cl,key=lambda k:-len(cl[k]))
y=0;x=0;rowh=0
sheet=np.full((6000,5400,3),60,np.uint8)
info=[]
for cid in order[:80]:
    img=render(cid);h,w=img.shape[:2]
    if x+w>5400: x=0;y+=rowh+20;rowh=0
    if y+h>6000: break
    sheet[y:y+h,x:x+w]=img; cv2.putText(sheet,str(cid),(x+2,y+30),cv2.FONT_HERSHEY_SIMPLEX,1,(0,0,255),2)
    info.append((cid,len(cl[cid]),x,y,w,h)); x+=w+20; rowh=max(rowh,h)
cv2.imwrite('clsheet.png',sheet); print(info)
