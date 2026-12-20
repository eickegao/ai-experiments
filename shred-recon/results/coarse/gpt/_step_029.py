from p1 import *
for i in photo[3]:print(i,ps[i][-3:-1].reshape(2,12,8,3).mean((0,2,3)).astype(int))
for i in cap:print(i,ps[i][1:3].reshape(2,12,8,3).mean((0,2,3)).astype(int))