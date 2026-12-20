import cv2
import numpy as np
import json
from PIL import Image

# Write initial dummy files so something exists early
for i in range(1, 5):
    Image.new("RGB", (1728, 2232), (255, 255, 255)).save(f"page{i}.png")

keys = [
  "invoice_number", "invoice_total_due", "invoice_customer", "invoice_reference_code",
  "letter_recipient", "letter_sender", "letter_meeting_place", "letter_meeting_time",
  "letter_password", "photo_subject", "photo_caption_name", "doodle_message", "doodle_signed_by"
]
with open("answers.json", "w") as f:
    json.dump({k: "" for k in keys}, f, indent=2)

img = cv2.imread("tray.png")
print("tray shape:", img.shape, "dtype:", img.dtype)
# Save a downscaled preview
small = cv2.resize(img, (0, 0), fx=0.15, fy=0.15, interpolation=cv2.INTER_AREA)
cv2.imwrite("tray_small.png", small)

# Sample corner pixels / histogram to understand background
print("corner BGR:", img[0,0], img[0,-1], img[-1,0], img[-1,-1])
