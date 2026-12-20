
code=r'''
import numpy as np, cv2, pickle
OP=np.load('OP.npy'); N=OP.shape[0]
short=(OP[:,0,312:].reshape(N,-1).max(1)==0)
feat=np.load('feat.npy')
iscream=feat[:,1]>0.3
edges,edges2=pickle.load(open('edges.pkl','rb'))
pos={i:(i,0,0,0) for i in range(N)}
cl={i:[i] for i in range(N)}
def try_merge(a,oa,b,ob,dr,dc):
    ca,ra,cca,coa=pos[a]; cb,rb,ccb,cob=pos[b]
    if ca==cb or iscream[a]!=iscream[b]: return False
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
def run(t1=25,vr=0.6,t2=12,r2=0.8):
    nm=0
    for cost,ratio,typ,a,b in edges:
        if cost>t1: break
        if typ=='V' and ratio>vr: continue
        nm+=try_merge(a//2,a%2,b//2,b%2,*((0,1) if typ=='H' else (1,0)))
    for cost,ratio,typ,a,b in edges2:
        if cost>t2: break
        if ratio>r2: continue
        nm+=try_merge(a//2,a%2,b//2,b%2,0,1)
    return nm
def render(cid):
    ms=cl[cid]; rs=[pos[m][1] for m in ms]; cs=[pos[m][2] for m in ms]
    r0,c0=min(rs),min(cs)
    img=np.full(((max(rs)-r0+1)*320,(max(cs)-c0+1)*32,3),(180,120,200),np.uint8)
    for m in ms:
        _,r,c,o=pos[m]; img[(r-r0)*320:(r-r0+1)*320,(c-c0)*32:(c-c0+1)*32]=OP[m,o]
    return img
def sheet(order,fn,W=5400,Hh=6000):
    y=0;x=0;rowh=0
    sh=np.full((Hh,W,3),60,np.uint8); info=[]
    for cid in order:
        img=render(cid);h,w=img.shape[:2]
        if x+w>W: x=0;y+=rowh+20;rowh=0
        if y+h>Hh: break
        sh[y:y+h,x:x+w]=img; cv2.putText(sh,str(cid),(x+2,y+30),cv2.FONT_HERSHEY_SIMPLEX,1,(0,0,255),2)
        info.append((cid,len(cl[cid]),x,y,w,h)); x+=w+20; rowh=max(rowh,h)
    cv2.imwrite(fn,sh); return info
'''
open('asm.py','w').write(code)
from asm import *
print(run(), len(cl), sorted([len(v) for v in cl.values()],reverse=True)[:50])
pickle.dump((pos,cl),open('clusters.pkl','wb'))
order=sorted(cl,key=lambda k:-len(cl[k]))
cr=[c for c in order if iscream[cl[c][0]] and len(cl[c])>1]
wh=[c for c in order if not iscream[cl[c][0]] and len(cl[c])>2]
print(len(cr),len(wh))
print(sheet(cr,'cream.png',3600,4000)[:5])
print(sheet(wh,'white.png',5400,6000)[:5])
