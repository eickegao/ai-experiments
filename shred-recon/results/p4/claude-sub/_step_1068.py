
code=r'''
import numpy as np, pickle, cv2, json, collections, time
OP=np.load('OP.npy'); N=OP.shape[0]
short=(OP[:,0,312:].reshape(N,-1).max(1)==0)
feat=np.load('feat.npy'); iscream=feat[:,1]>0.3
ptype=np.load('ptype.npy')
def build(photo_rows_file='photo_rows.pkl',c0=9,letter_file='letrows2.pkl'):
    grids={k:-np.ones((7,54,2),int) for k in 'LPDI'}
    used=set()
    def put(t,r,c,m,o):
        if m in used or not(0<=c<54) or grids[t][r,c,0]>=0: return False
        if short[m]!=(r==6): return False
        grids[t][r,c]=(m,o); used.add(m); return True
    res=pickle.load(open(letter_file,'rb'))
    for r in range(1,7):
        for k,(i,o) in enumerate(res[r][0]): put('L',r,5+k,i,o)
    _,gr=pickle.load(open('sig_greet.pkl','rb'))
    for k,(i,o) in enumerate(gr): put('L',0,8+k,i,o)
    rows=pickle.load(open(photo_rows_file,'rb'))
    for r,row in enumerate(rows):
        for k,x in enumerate(row):
            if x: put('P',r,c0+k,x[0],x[1])
    sres,rm,rs=pickle.load(open('solved.pkl','rb'))
    cap=[(i,1-o) for i,o in reversed(sres[5])]
    for k,(i,o) in enumerate(cap): put('P',6,c0+(35-len(cap))//2+k,i,o)
    ban=[(i,1-o) for i,o in reversed(sres[0])]
    for k,(i,o) in enumerate(ban): put('I',0,k,i,o)
    pos,cl=pickle.load(open('clusters.pkl','rb'))
    def fits(g,cells,r0,c0_):
        for r,c,m,o in cells:
            R,C=r+r0,c+c0_
            if not(0<=R<7 and 0<=C<54) or g[R,C,0]>=0: return False
            if short[m]!=(R==6): return False
        return True
    items=[]
    for cid,ms in cl.items():
        ms=[m for m in ms if m not in used]
        if not ms or iscream[ms[0]]: continue
        cnt=collections.Counter(ptype[m] for m in ms if ptype[m] not in 'BL')
        t=cnt.most_common(1)[0][0] if cnt else 'B'
        items.append((len(ms),cid,t,ms))
    items.sort(reverse=True)
    for n,cid,t,ms in items:
        if t=='B': continue
        r0=min(pos[m][1] for m in ms); cc=min(pos[m][2] for m in ms)
        cells=[(pos[m][1]-r0,pos[m][2]-cc,m,pos[m][3]) for m in ms]
        done=False
        rowsord=range(7) if t!='I' else [1,2,3,4,5,6,0]
        for R in rowsord:
            for C in range(54):
                if fits(grids[t],cells,R,C):
                    for r,c,m,o in cells: put(t,r+R,c+C,m,o)
                    done=True;break
            if done: break
    for m in range(N):
        if m in used: continue
        t=ptype[m]
        if iscream[m]: order='LIDP'
        else: order={'P':'PDI','D':'DIP','I':'IDP','B':'PIDL','L':'LIDP'}[t]+'L'
        ok=False
        for tt in order:
            g=grids[tt]; rws=[6] if short[m] else range(6)
            for r in rws:
                cs=np.where(g[r,:,0]<0)[0]
                if len(cs): ok=put(tt,r,cs[0],m,0); break
            if ok: break
    return grids,used
def render(grids):
    for k,t in enumerate('ILPD'):
        g=grids[t]
        img=np.full((2240,1728,3),255,np.uint8)
        if t=='L': img[:]=(235,248,253)
        for r in range(7):
            for c in range(54):
                m,o=g[r,c]
                if m>=0: img[r*320:(r+1)*320,c*32:(c+1)*32]=OP[m,o]
        cv2.imwrite(f'page{k+1}.png',img[:2232])
'''
open('final.py','w').write(code)
import final, pickle
grids,used=final.build()
final.render(grids)
print(len(used),{k:int((g[...,0]>=0).sum()) for k,g in grids.items()})
pickle.dump(grids,open('grids_final.pkl','wb'))
