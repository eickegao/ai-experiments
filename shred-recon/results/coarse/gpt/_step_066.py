s=open('p4.py').read().split('if __name__')[0]+'''F[11]=224
S=[-307,289,-338,-310,278,323,-327,324,304,-329,277,333,-345,316,335,-297,-337,326]
draw=[[-57]+E+B,A,F,D,S]
if __name__=='__main__':save(draw,4)
''';open('p4.py','w').write(s);exec(s)