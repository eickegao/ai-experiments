open('lefinal.py','w').write('''from tryl import *
fixed=[[-0,-976,0],[-1126,-1232,478],[437,31,-738],[-394,1319,36],[-358,629,-1455],[280,296,554],[763,-316,69]]
out=np.full((2232,1728,3),[238,248,255],np.uint8)
for j,r in enumerate(rows):
 a,m,b=fixed[j];ids=[None]*54;ids[4],ids[6],ids[49]=a,m,b;x=7+int(j==6);ids[x:x+len(r)]=r
 free=[i for i in ls[j] if i not in ids];
 for k,i in enumerate(ids):
  if not i and j>0 and 4<k<49:i=free.pop()
  if i:out[j*320:j*320+len(get(i)),k*32:k*32+32]=get(i)
cv2.imwrite('page2.png',out)
''');exec(open('lefinal.py').read());print(len(set(np.load('phids.npy'))));save(3,[]);save(4,[])
import json
ans=dict(invoice_number='',invoice_total_due='',invoice_customer='',invoice_reference_code='',letter_recipient='Clementine',letter_sender='Barnaby',letter_meeting_place='the old lighthouse',letter_meeting_time='Saturday at 6:40 in the evening',letter_password='MOONBEAM',photo_subject='A golden retriever sits on a wooden porch holding a red frisbee in its mouth.',photo_caption_name='Biscuit',doodle_message='',doodle_signed_by='');json.dump(ans,open('answers.json','w'),indent=2)
cv2.imwrite('preview.png',cv2.resize(np.hstack([cv2.imread(f'page{i}.png') for i in [1,2]]),(1382,893)))