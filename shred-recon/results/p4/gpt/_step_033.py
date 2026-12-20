s=open('ph.py').read().replace('rev(rr[0][-38:])','rr[0][-38:]');s=s.split('rows.append')[0]+'''cap=[-622,-624,-96,270,-304,-1312,1237,-1113,-353,-348,-238,-416,1464,294,1476,1267,389,1161,-1482,641,121,-743,919,1039]
last=cap+[int(i) for i in last if i and i not in cap and i!=-820];print(last,len(last));save(1,[[0]*7+r for r in rows]+[[0]*5+last]);np.save('phids.npy',np.abs(sum(rows,[])+last))
''';open('ph.py','w').write(s);exec(s)
print(np.mean(get(-255)[:8],axis=(0,2)));print(len(set(np.load('phids.npy'))));print([i for i in letter[:100] if (get(i)[:,:,2]<250).sum()<50]);
for i in letter[:35]:
 p=get(i);l=np.where(np.median(p[:,:,1],axis=1)<230)[0];print(i,len(p),l[:18])