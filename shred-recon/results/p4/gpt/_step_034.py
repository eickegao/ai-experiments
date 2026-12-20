from common import *;from collections import Counter
patterns=[]
for i in letter:
 p=get(i).astype(float);a=np.where(((np.linalg.norm(p-[232,214,201],axis=2)<20).sum(1)>10))[0];patterns.append(tuple(map(int,a)))
print(Counter(patterns).most_common(22));show([i for i,a in zip(letter,patterns) if len(a)==0],'bl',28,.89)