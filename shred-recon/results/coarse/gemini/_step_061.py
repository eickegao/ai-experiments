import cv2
import numpy as np

img = cv2.imread("page2.png")

# Make an exploded montage of Row 3 pieces (cols 1..16) and Row 4 pieces (cols 1..16) with 8px red separators and big index labels 1..16 so we can read every single piece's exact letters!
bars = []
for r, (y0, y1) in [(3, (1440, 1920)), (4, (1920, 2232))]:
    pieces_vis = []
    for c in range(1, 17):
        p = img[y0:y1, c*96:(c+1)*96].copy()
        cv2.putText(p, f"{c}", (28, 85 if r==4 else 280), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 255), 2)
        pieces_vis.append(p)
        sep = np.full((y1 - y0, 6, 3), [0, 0, 220], dtype=np.uint8)
        pieces_vis.append(sep)
    bars.append(np.concatenate(pieces_vis, axis=1))

# Pad bar 4 height or stack with white space
h_tot = bars[0].shape[0] + 20 + bars[1].shape[0]
w_tot = bars[0].shape[1]
mont = np.full((h_tot, w_tot, 3), 255, dtype=np.uint8)
mont[:bars[0].shape[0]] = bars[0]
mont[bars[0].shape[0]+20:] = bars[1]
cv2.imwrite("r34_exploded.png", mont)
print("Saved r34_exploded.png", mont.shape)
