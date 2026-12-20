from invert import *;log=pickle.load(open('log','rb'));print([(i,round(np.rad2deg(fixed[i][1]),6),round(np.rad2deg(meta[i][1]),6)) for i,z in log.items() if z[2]>17]);
for i in [85,291,77]:
 f,d,uv=solve(i);print(i,[(x.round(3).tolist(),y.round().tolist()) for x,y in zip(uv,d) if np.abs(y).mean()>18][:10])