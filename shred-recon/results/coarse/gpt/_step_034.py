open('p2.py','w').write('''from sets import *
header=[29,-194,178,31,-248,150,-182,88,-179,-230,53,121,154,-95,33,131,-123,-59]
bill=[0,-211,118,-171,-174,14,-56,148,141,165,251,175,191,-145,96,105,87,0]
table=[0,-15,71,-247,51,-134,39,41,170,143,225,219,210,-243,102,-28,133,0]
total=[0,186,48,142,73,161,-16,149,-193,-89,-18,-250,49,221,-181,98,-61,0]
foot=[0,-328,285,-320,-293,283,-340,-308,325,279,-281,-284,-300,-306,305,341,287,0]
invoice=[header,bill,table,total,foot]
if __name__=='__main__':
 save(invoice,2);print([i for i in inv if i not in [abs(x) for r in invoice for x in r]]);c.imwrite('i.png',c.resize(c.imread('page2.png'),(1188,1535),interpolation=c.INTER_AREA))
''');exec(open('p2.py').read())