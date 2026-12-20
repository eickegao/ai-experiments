open('ifinal.py','w').write('''from invoice import *
L=[{} for j in R];L[0]={3:A0};L[1]={3:A1,28:B1[:6],36:B1[6:]};
for j in [2,3,4]:
 L[j]={3:[[1051],[-923],[-952]][j-2],4:globals()['A'+str(j)],(27 if j==2 else 28):globals()['B'+str(j)],(32 if j==4 else 35):globals()['C'+str(j)],43:globals()['D'+str(j)],50:[[-948],[-1048],[1386]][j-2]}
L[5]={3:A5,43:D5};L[6]={3:A6,50:[-1428]}
im=np.full((2232,1728,3),255,np.uint8)
for j,l in enumerate(L):
 a=[0]*54
 for k,h in l.items():a[k:k+len(h)]=h
 free=[i for i in R[j] if i not in a];
 for k,i in enumerate(a):
  if not i and (j==0 or j in [2,3,4,6] and 3<k<50):a[k]=free.pop()
 print(j,free)
 im[j*320:j*320+len(row(a))]=row(a)
cv2.imwrite('page3.png',im);cv2.imwrite('prev3.png',cv2.resize(im,(1037,1339),interpolation=cv2.INTER_AREA))
''');exec(open('ifinal.py').read());import json;a=json.load(open('answers.json'));a.update(invoice_number='BP-20417',invoice_total_due='$1,504.13',invoice_customer='Marigold Bakery',invoice_reference_code='KESTREL-88');json.dump(a,open('answers.json','w'),indent=2)