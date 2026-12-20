open('extract.py','w').write('''import cv2 as c,numpy as np
a=c.imread('tray.png'); b,g,r=[x.astype('int16') for x in c.split(a)]
mask=(((r-b<66)|(r-b>114)|(r<145)|(r>244)|(abs(2*g-b-r)>21)|(g-b<23)|(r-g<28))).astype('uint8')
mask=c.morphologyEx(mask,c.MORPH_OPEN,np.ones((4,4),np.uint8),anchor=(1,1))
mask=c.morphologyEx(mask,c.MORPH_CLOSE,np.ones((7,7),np.uint8))
cs=sorted(c.findContours(mask,c.RETR_EXTERNAL,c.CHAIN_APPROX_SIMPLE)[0],key=c.contourArea,reverse=True)
rs=[c.minAreaRect(t) for t in cs];good=lambda r:abs(min(r[1])-96)<3 and min(abs(max(r[1])-n) for n in (480,312))<3
print(len(cs),sum(good(r) for r in rs));print([(i,tuple(map(round,p)),tuple(map(round,d)),int(c.contourArea(cs[i]))) for i,(p,d,t) in enumerate(rs[:370]) if not good(rs[i])][:65]);c.imwrite('mask.png',mask*255)
''');exec(open('extract.py').read())