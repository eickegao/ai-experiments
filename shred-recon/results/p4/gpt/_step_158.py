from dr import *;print('remaining colors')
for j in [11,13,17,20,24,29,32,37,46,47,53,76,85,93,94]:
 print(j,' | '.join(str(r) for r in edges(T[j])[:2]),'b',edges(T[j])[3][:5]);
for i in [453,675,913,-954,-81,117,-1332,404,-1507,1285,-284,-690,-461,881,818,556,-742,492,435,368,246,1505]:
 p=get(i);m=(p[:,:,1]<240);print(i,int(m[0].sum()),int(m[-1].sum()),int(m[1:-1].sum()))
print('used',X[1]);print('X0',X[0]);