import numpy as np
from PIL import Image
warped = np.array(Image.open('piece_full.png'))
arrw = warped.astype(np.int16)
devw = np.maximum(np.abs(arrw[:,:,0]-arrw[:,:,1]-50), np.abs(arrw[:,:,1]-arrw[:,:,2]-48))
# also pure white
white = (warped[:,:,0] > 250) & (warped[:,:,1] > 250) & (warped[:,:,2] > 250)
paper = devw > 10
print('paper pixels', paper.sum(), 'white', white.sum())
ys, xs = np.where(paper)
print('paper bbox x', xs.min(), xs.max(), 'y', ys.min(), ys.max(), 'w', xs.max()-xs.min()+1, 'h', ys.max()-ys.min()+1)
ys, xs = np.where(white)
print('white bbox x', xs.min(), xs.max(), 'y', ys.min(), ys.max(), 'w', xs.max()-xs.min()+1, 'h', ys.max()-ys.min()+1)

# The issue might be another piece in the corner. Let's look at connected components of paper
import cv2
num, labels, stats, cent = cv2.connectedComponentsWithStats(paper.astype(np.uint8), connectivity=8)
print('components', num)
for i in range(1, num):
    print(i, 'area', stats[i, cv2.CC_STAT_AREA], 'bbox', stats[i, cv2.CC_STAT_LEFT], stats[i, cv2.CC_STAT_TOP], stats[i, cv2.CC_STAT_WIDTH], stats[i, cv2.CC_STAT_HEIGHT])
