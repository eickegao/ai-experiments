import time;from invert import *;start=time.time()
for i in range(1,11):f,d,uv=solve(i)
print(time.time()-start)