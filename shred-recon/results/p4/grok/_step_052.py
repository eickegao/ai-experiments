import json
from PIL import Image
import numpy as np

# placeholder outputs so something exists
blank = np.full((2232, 1728, 3), 255, np.uint8)
for i in range(1, 5):
    Image.fromarray(blank).save(f'page{i}.png')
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
  "photo_subject": "",
  "photo_caption_name": "",
  "doodle_message": "",
  "doodle_signed_by": "",
}
with open('answers.json', 'w') as f:
    json.dump(answers, f, indent=2)
print('placeholders written')
