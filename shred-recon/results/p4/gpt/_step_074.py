from tryl import *
for i in [976,-1232,31,1319,629,296,-316]:print(i,get(i)[100,:,1]);print(get(i)[0,15],get(i)[-1,15]);
for j,r in enumerate(rows):
 p=row(r);print(j,[(a,np.where(p[a:a+80,:,2]<130)[1].min()) for a in range(0,len(p),80) if p[a:a+80,:,2].min()<130]);
