s=open('extract.py').read().replace('mask=c.morphologyEx(mask,c.MORPH_OPEN','''grad=c.morphologyEx(a,c.MORPH_GRADIENT,np.ones((3,3),np.uint8)).max(2)
mask[grad>34]=1
mask=c.morphologyEx(mask,c.MORPH_OPEN''').replace('print(len(cs)','print(sum(good(r) and max(r[1])<350 for r in rs));print(len(cs)');open('ex2.py','w').write(s);exec(s)