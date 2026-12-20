from groups import *;b=rev(B[2])+[1162]+B[1]+rev(B[0]);cv2.imwrite('bx.png',row(b));
for l in [b]:
 d=dists(l);print([(int(i),int(j),round(float(d[k,k+1]),2)) for k,(i,j) in enumerate(zip(l,l[1:])) if d[k,k+1]>6]);
print([(i,border(i)) for i in chain(16,8)]);