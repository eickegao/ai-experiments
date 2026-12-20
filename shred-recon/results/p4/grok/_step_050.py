import numpy as np
from PIL import Image
w = np.array(Image.open('white_piece.png'))
# it's 4x repeated in height. original was 50 rows. 
print(w.shape)
# just recompute from saved? the file is stretched. Let me re-extract quickly... 
# actually I can use the printed data. Let me compute gradient from a fresh extract
# I'll re-run a compact version and also check a dark photo piece and a colored piece.
print('skip')
