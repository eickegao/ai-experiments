
import numpy as np, pickle
from solver import CH
rows=pickle.load(open('photo_rows.pkl','rb'))
t=rows[0]
cs=[float(CH[t[k][0]*2+t[k][1], t[k+1][0]*2+t[k+1][1]]) for k in range(len(t)-1)]
print(np.round(cs,1))
