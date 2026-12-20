open('groups.py','w').write('''from dw import *
B,h=match(bottom,cut=1.2,lim=22);T,h=match(upper,cut=2,lim=28)
def chain(*js):return sum([j if type(j)==list else T[j] if j>=0 else rev(T[-j]) for j in js],[])
def border(i):
 p=get(i);m=(np.max(p,axis=2)<85);w=np.where(m.sum(1)>21)[0];return ','.join(map(str,[w.min(),w.max()])) if len(w) else ''
if __name__=='__main__':
 for j,t in enumerate(T):print(j,t,border(t[0]),border(t[-1]))
''');exec(open('groups.py').read())