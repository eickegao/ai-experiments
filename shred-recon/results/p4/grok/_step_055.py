import numpy as np
from PIL import Image
import cv2

# re-extract a few and save full res, short dim repeated x4 for viewing
dev = np.load('dev.npy')
img = np.array(Image.open('tray.png'))
mask = (dev > 8).astype(np.uint8) * 255
contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
cands = [c for c in contours if cv2.contourArea(c) > 8000]

# I'll just import the function by exec of the previous logic... it's not saved.
# Let me save 4 full pieces by re-running a compact version inline.
# To save time, I'll copy the function. Actually let me just write the full extractor to a file and run it.

print('will write full script')
print('cands', len(cands))
