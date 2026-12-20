open('dr.py','w').write('''from analysisd import *
X=[chain(-66,22,30,25,-3,-76,5),chain(-19,23,-12,-37,-85),chain(-2,6),chain(-16,8,rev(T[0])),chain(4,7,26,43,70,10,55,28,-15),T[1],chain(-18,msg,[-189]),chain(53,17,-94,24,-29)]
if __name__=='__main__':
 print([len(x) for x in X]);stack(X,'xx',54,.84)
''');exec(open('dr.py').read())