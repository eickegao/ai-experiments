import cv2
import numpy as np

img = cv2.imread("page2.png")
vis = img.copy()
row_ys = [(0, 480), (480, 960), (960, 1440), (1440, 1920), (1920, 2232)]

for r, (y0, y1) in enumerate(row_ys):
    cv2.line(vis, (0, y0), (1728, y0), (0, 0, 255), 2)
    for c in range(18):
        x0 = c * 96
        cv2.line(vis, (x0, y0), (x0, y1), (180, 220, 180), 1)
        cv2.putText(vis, f"{c}", (x0 + 22, y0 + 36), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 255), 2)

cv2.imwrite("page2_labeled.png", vis)

# Also print exact x_min and x_max of non-background content in every column of Row 0, Row 1, Row 2, Row 3, Row 4!
for r, (y0, y1) in enumerate(row_ys):
    print(f"=== ROW {r} ===")
    row_patch = img[y0:y1]
    med = np.median(row_patch[:, 100:-100, :], axis=1) # (H, 3)
    for c in range(18):
        cp = row_patch[3:-3, c*96+2:(c+1)*96-2].astype(np.float32)
        dev = np.abs(cp - med[3:-3, None, :]).max(axis=2) > 10
        if dev.sum() == 0:
            print(f"  col {c:2d}: [EMPTY/BG]")
        else:
            ys, xs = np.where(dev)
            print(f"  col {c:2d}: pix={dev.sum():4d}, x=({xs.min()+2:2d}..{xs.max()+2:2d}), y=({ys.min()+3:3d}..{ys.max()+3:3d})")
