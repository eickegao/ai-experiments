s=open('extract.py').read().split('cs=cv')[0].replace('d<60','d<52').replace('>1.1','>1.5');open('extract.py','w').write(s+'''m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8));cs=[c for c in cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)[0] if cv2.contourArea(c)>100];
full=[];part=[]
for c in cs:
 t=cv2.minAreaRect(c)
 (full if max(t[1])>310 else part).append(c)
print(len(full),len(part))
for i,c in enumerate(part):
 if c is None: continue
 for j in range(i+1,len(part)):
  if part[j] is None:continue
  cc=np.concatenate([c,part[j]]);w,h=sorted(cv2.minAreaRect(cc)[1]);
  if w<34 and h<321:c=cc;part[j]=None
 print(cv2.minAreaRect(c));full.append(c)
rects=[cv2.minAreaRect(c) for c in full];print(len(rects)); print(sum(max(t[1])<316 for t in rects))
print([t for t in rects if abs(min(t[1])-32)>.5 or abs(max(t[1])-316)>4.55 or abs(max(t[1])-316)<3.4][:30])
''');exec(open('extract.py').read())