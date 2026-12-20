from invwork import *
for j in range(7):
 r=sum(sortinv(j),[]);print(j,r); show(r,'so'+str(j),min(len(r),24))