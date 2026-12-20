from dr import *
for j,t in enumerate([X[4],rev(X[3]),X[5],rev(X[2]),rev(X[4]),X[3]]):
 print(j,len(t),*[r for r in edges(t)[2:]])