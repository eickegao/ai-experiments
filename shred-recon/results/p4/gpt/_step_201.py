from PIL import Image
import json,os
for i in range(1,5):
 name=f'page{i}.png';a=Image.open(name);a.load();assert a.size==(1728,2232) and a.mode=='RGB' and a.format=='PNG';print(name,a.size,os.path.getsize(name))
keys='invoice_number invoice_total_due invoice_customer invoice_reference_code letter_recipient letter_sender letter_meeting_place letter_meeting_time letter_password photo_subject photo_caption_name doodle_message doodle_signed_by'.split();answers=json.load(open('answers.json'));assert set(answers)==set(keys) and all(isinstance(answers[k],str) and answers[k] for k in keys);print(len(answers),'answers')