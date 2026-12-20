
import numpy as np, pickle, cv2, json, collections, time
from scipy.optimize import linear_sum_assignment
t0=time.time()
from solver import solve, CH
OP=np.load('OP.npy'); N=OP.shape[0]
CV=np.load('CV.npy')
short=(OP[:,0,312:].reshape(N,-1).max(1)==0)
feat=np.load('feat.npy'); iscream=feat[:,1]>0.3
ptype=np.load('ptype.npy')
grids={k:-np.ones((7,54,2),int) for k in 'LPDI'}
used=set()
def put(t,r,c,m,o):
    if m in used or grids[t][r,c,0]>=0: return False
    grids[t][r,c]=(m,o); used.add(m); return True
# ---- letter
res=pickle.load(open('letrows2.pkl','rb'))
for r in range(1,7):
    for k,(i,o) in enumerate(res[r][0]): put('L',r,5+k,i,o)
_,gr=pickle.load(open('sig_greet.pkl','rb'))
for k,(i,o) in enumerate(gr): put('L',0,8+k,i,o)
# ---- photo
mn=OP.min(-1).astype(int)  # N,2,320,32
top=[]
for i in range(N):
    if iscream[i] or short[i]: continue
    for o in (0,1):
        if mn[i,o,2:10,4:28].mean()>235 and (mn[i,o,200:318,2:30]<225).mean()>0.8 and ptype[i]=='P':
            top.append((i,o)); break
print('top row',len(top))
toprow=solve(top,allow_flip=False)
Wp=len(toprow); c0=(54-Wp)//2
for k,(i,o) in enumerate(toprow): put('P',0,c0+k,i,o)
cur=list(toprow)
Pset=[i for i in range(N) if ptype[i]=='P' and not short[i]]
for r in range(1,6):
    cand=[(i,o) for i in Pset if i not in used for o in (0,1)]
    if not cand: break
    M=np.array([[CV[a*2+oa,b*2+ob] for (b,ob) in cand] for (a,oa) in cur])
    # forbid using both orientations of the same piece: solve then fix greedily
    rr,cc=linear_sum_assignment(M)
    nxt=[None]*len(cur); seen=set()
    for a,b in sorted(zip(rr,cc),key=lambda t:M[t[0],t[1]]):
        i,o=cand[b]
        if i in seen: continue
        seen.add(i); nxt[a]=(i,o)
    for k in range(len(cur)):
        if nxt[k] is None:
            for b in np.argsort(M[k]):
                i,o=cand[b]
                if i not in seen: seen.add(i); nxt[k]=(i,o); break
    for k,(i,o) in enumerate(nxt): put('P',r,c0+k,i,o)
    print('row',r,round(float(np.mean([M[k,cand.index(nxt[k])] for k in range(len(cur))])),1))
    cur=nxt
pickle.dump((grids,used),open('final_stage1.pkl','wb'))
img=np.full((2240,1728,3),255,np.uint8)
g=grids['P']
for r in range(7):
    for c in range(54):
        m,o=g[r,c]
        if m>=0: img[r*320:(r+1)*320,c*32:(c+1)*32]=OP[m,o]
cv2.imwrite('ptest.png',img[:2232]); print(time.time()-t0)
ans={"invoice_number":"BP-20417","invoice_total_due":"$1,504.13","invoice_customer":"Marigold Bakery","invoice_reference_code":"KESTREL-88","letter_recipient":"Lucienne","letter_sender":"Barnaby","letter_meeting_place":"the old lighthouse","letter_meeting_time":"Saturday at 6:40 in the evening","letter_password":"MOONBEAM","photo_subject":"A golden retriever dog holding a red frisbee in its mouth on a wooden porch by a blue door and flower pots.","photo_caption_name":"Biscuit","doodle_message":"TREASURE IS UNDER THE THIRD OAK TREE","doodle_signed_by":"Juno, age 7"}
json.dump(ans,open('answers.json','w'),indent=1)
