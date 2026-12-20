import json
from PIL import Image
import numpy as np

answers = {
  "invoice_number": "",
  "invoice_total_due": "",
  "invoice_customer": "",
  "invoice_reference_code": "",
  "letter_recipient": "",
  "letter_sender": "",
  "letter_meeting_place": "",
  "letter_meeting_time": "",
  "letter_password": "",
  "photo_subject": "A light-colored dog in front of a house with gray horizontal siding and a blue door.",
  "photo_caption_name": "",
  "doodle_message": "",
  "doodle_signed_by": "",
}
with open('answers.json', 'w') as f:
    json.dump(answers, f, indent=2)
print('answers written')
print(json.dumps(answers, indent=2))

# confirm pages exist and are the right size
for i in range(1, 5):
    im = Image.open(f'page{i}.png')
    print(i, im.size)
