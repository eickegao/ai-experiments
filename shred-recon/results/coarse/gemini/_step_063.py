import cv2
import numpy as np
import json
import os

page2 = cv2.imread("page2.png")

def permute_row(img, y0, y1, perm):
    assert len(perm) == 18 and sorted(perm) == list(range(18)), f"Bad perm: {perm}"
    cols = [img[y0:y1, c*96:(c+1)*96].copy() for c in range(18)]
    img[y0:y1, :] = np.concatenate([cols[c] for c in perm], axis=1)

# Row 0: [7, 15, 16, 17, 0, 1, 2, 3, 4, 5, 6, 8, 13, 9, 10, 11, 12, 14]
permute_row(page2, 0, 480, [7, 15, 16, 17, 0, 1, 2, 3, 4, 5, 6, 8, 13, 9, 10, 11, 12, 14])

# Row 1: [0] + [1, 6, 2, 13, 14, 15, 8, 11, 9, 10, 5, 3, 4, 12, 7, 16] + [17]
p12 = [0, 1, 6, 2, 13, 14, 15, 8, 11, 9, 10, 5, 3, 4, 12, 7, 16, 17]
permute_row(page2, 480, 960, p12)
permute_row(page2, 960, 1440, p12)

# Row 3: [0] + [8, 12, 13, 9, 14, 10, 11, 15, 16, 1, 2, 3, 4, 5, 6, 7] + [17]
permute_row(page2, 1440, 1920, [0, 8, 12, 13, 9, 14, 10, 11, 15, 16, 1, 2, 3, 4, 5, 6, 7, 17])

# Row 4: [0] + [1, 2, 5, 7, 4, 3, 6, 8, 9, 10, 11, 12, 13, 14, 15, 16] + [17]
permute_row(page2, 1920, 2232, [0, 1, 2, 5, 7, 4, 3, 6, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17])

cv2.imwrite("page2.png", page2)

# Remove temporary helper files so working directory is super clean, keeping tray.png and required outputs
for tmp in ["tray_small.png", "crop_test.png", "crop_mask_vis.png", "crop_fg_clean.png", "cream_test_raw.png", "page2_labeled.png", "r34_exploded.png", "pieces.npz"]:
    if os.path.exists(tmp):
        os.remove(tmp)

# Verify dimensions and format of page1..page4 and answers.json!
for i in range(1, 5):
    im = cv2.imread(f"page{i}.png")
    print(f"page{i}.png: shape={im.shape}, dtype={im.dtype}")

with open("answers.json") as f:
    ans = json.load(f)
print("answers.json keys:", len(ans))
for k, v in ans.items():
    print(f"  {k}: {v}")
