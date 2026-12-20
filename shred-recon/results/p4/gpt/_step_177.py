s=open('refine.py').read().replace('if abs(i) in phids and n==320:', 'if abs(i) in phids and n==320:').replace('  res=b-np.clip(pred-.43,0,255)','  res=target-np.clip(pred,0,255)').replace(' # clip observations',' target=b+0.44*((b>0)&(b<255)).astype(\'f\')\n # clip observations');open('refine.py','w').write(s)
open('rerender.py','w').write('''from refine import *
ind=np.load('index.npy');results=[]; t=time.time()
for j,l in enumerate(ind):
 a=np.empty((2232,1728,3),np.uint8)
 for k,r in enumerate(l):
  for c,i in enumerate(r):
   p=get(i)
   if np.min(p)<230:
    p=reconstruct(int(i),17 if j==0 else 23).round().astype('uint8')
   a[k*320:k*320+len(p),c*32:(c+1)*32]=p
 results.append(a);cv2.imwrite(f'inv{j+1}.png',a);print(j,time.time()-t)
np.save('inverted.npy',results)
''');exec(open('rerender.py').read())