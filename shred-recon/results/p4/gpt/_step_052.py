open('tryl.py','w').write('''from let_work import *
def seq(*q):
 return sum(([i] if isinstance(i,int) else list(range(i[0],i[1]+1)) for i in q),[])
orders=[seq((7,10),13,11,1,0,14,12,(2,6)),seq((32,35),(21,31),(5,20),(2,4),0,1),seq((0,27)),seq((9,13),(15,18),28,(25,27),(0,8),(22,24),14,(19,21),29),seq(10,11,24,(5,8),22,21,23,25,26,14,15,18,12,13,19,20,27,16,17,0,1,2,3,4,9),seq((6,11),17,18,20,(0,5),19,15,16,12,13,14),seq((9,11),15,16,(12,14),19,20,(6,8),(3,5),23,22,17,18,21,(0,2))]
rows=[[l[i] for i in o] for l,o in zip(flats,orders)]
stack(rows,'lt',36,1)
''');exec(open('tryl.py').read())