import os, sys, json
import cv2
import numpy as np
from PIL import Image

print("Python:", sys.executable)
print("CPU count:", os.cpu_count())
print("Files:", os.listdir("."))

img = cv2.imread("tray.png")
print("tray.png shape:", img.shape, img.dtype)

# Write initial dummy deliverables right away
blank = np.full((2232, 1728, 3), 255, dtype=np.uint8)
for i in range(1, 5):
    cv2.imwrite(f"page{i}.png", blank)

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
    "doodle_signed_by": ""
}
with open("answers.json", "w") as f:
    json.dump(answers, f, indent=2)

# Save a downscaled preview of tray.png and a crop
small = cv2.resize(img, (img.shape[1]//8, img.shape[0]//8), interpolation=cv2.INTER_AREA)
cv2.imwrite("tray_small.png", small)
cv2.imwrite("tray_crop.png", img[500:1500, 500:1500])
print("Done initial check.")
