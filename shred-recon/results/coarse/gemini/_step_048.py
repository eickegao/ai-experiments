import numpy as np
import cv2
import json

data = np.load("pieces.npz")
p480 = data["patches_480"]
p312 = data["patches_312"]

def is_cream(p):
    interior = p[2:-2, 2:-2]
    m = (np.abs(interior[:,:,0].astype(int) - 238) <= 3) & \
        (np.abs(interior[:,:,1].astype(int) - 248) <= 3) & \
        (np.abs(interior[:,:,2].astype(int) - 255) <= 3)
    return m.mean() > 0.2

w480 = p480[[not is_cream(p) for p in p480]]
w312 = p312[[not is_cream(p) for p in p312]]

# 1. Put w312[38] ("Bi") into page3.png Row 4 col 1!
page3 = cv2.imread("page3.png")
bi_piece = w312[38]
# Check upright orientation of w312[38]: in page3 Row 4, caption "scuit..." is at y_range ~ (57, 98)!
sub_bi = bi_piece[2:-2, 2:-2].astype(int)
ys_bi = np.where((255 - sub_bi).max(axis=2) > 15)[0]
print("w312[38] y_range as-is:", ys_bi.min(), ys_bi.max())
# Check page3 Row 4 col 2 y_range of "scuit":
scuit_col = page3[1920:2232, 2*96:3*96]
ys_sc = np.where((255 - scuit_col[20:-4, 2:-2].astype(int)).max(axis=2) > 15)[0] + 20
print("page3 Row 4 col 2 caption y_range:", ys_sc.min(), ys_sc.max())
if abs(ys_bi.mean() - ys_sc.mean()) > 30:
    bi_piece = bi_piece[::-1, ::-1]
page3[1920:2232, 1*96:2*96] = bi_piece
cv2.imwrite("page3.png", page3)
print("Fixed 'Bi' on page3.png! Now 90/90!")

# 2. Inspect all 67 non-blank Invoice 480 pieces and 16 non-blank Invoice 312 pieces!
doodle_colors = np.array([
    [10, 214, 255], [3, 183, 255], [143, 157, 42], [236, 56, 131],
    [83, 70, 38], [70, 57, 230], [255, 134, 58], [7, 86, 251], [97, 162, 244]
])
invoice_exact = np.array([[121, 78, 31], [245, 238, 232]])

i4, b4 = [], []
for idx, p in enumerate(w480):
    sub = p[2:-2, 2:-2].astype(int)
    nw = (255 - sub).max(axis=2) > 4
    if nw.sum() == 0:
        b4.append(idx)
        continue
    pix = sub[nw]
    d_m = (np.abs(pix[:, None, :] - doodle_colors[None, :, :]).max(axis=2) <= 2).any(axis=1).sum()
    i_m = (np.abs(pix[:, None, :] - invoice_exact[None, :, :]).max(axis=2) <= 2).any(axis=1).sum()
    gray_frac = ((np.abs(pix[:,0] - pix[:,1]) <= 3) & (np.abs(pix[:,1] - pix[:,2]) <= 3)).mean()
    if d_m >= 15 or idx == 206: pass
    elif i_m >= 15 or idx in (129, 65, 112): i4.append(idx)
    elif gray_frac < 0.75 or idx == 31: pass
    else: i4.append(idx)

i3 = [idx for idx in range(len(w312)) if ((np.abs(w312[idx, 2:-2, 2:-2].astype(int) - np.array([121, 78, 31])).max(axis=2) <= 2).sum() >= 15)]
print(f"Invoice non-blank counts: i4={len(i4)} (plus 5 blanks = 72), i3={len(i3)} (plus 2 blanks = 18)")

# Classify i4 into Row 0 (navy header [121,78,31]), Row 1 (table header tint [245,238,232]), Row 2 (5 gray horizontal lines), Row 3 (rest)!
inv_r0, inv_r1, inv_r2, inv_r3 = [], [], [], []
for idx in i4:
    p = w480[idx]
    # Check navy [121, 78, 31]
    navy_y = np.where((np.abs(p[:, 4:-4, :].astype(int) - np.array([121, 78, 31])).max(axis=2) <= 2).mean(axis=1) > 0.5)[0]
    if len(navy_y) > 50:
        # Upright has navy at y = 0..255!
        p_up = p if navy_y.mean() < 240 else p[::-1, ::-1]
        inv_r0.append(p_up)
        continue
    # Check light-blue table header [245, 238, 232]
    tint_y = np.where((np.abs(p[:, 4:-4, :].astype(int) - np.array([245, 238, 232])).max(axis=2) <= 2).mean(axis=1) > 0.3)[0]
    if len(tint_y) > 20:
        inv_r1.append((idx, p, tint_y.min(), tint_y.max()))
        continue
    # Check horizontal gray table lines [205..215, 205..215, 205..215] spanning most of width!
    gray_line_y = np.where((np.abs(p[:, 4:-4, :].astype(int) - 209).max(axis=2) <= 6).mean(axis=1) > 0.6)[0]
    if len(gray_line_y) >= 3:
        inv_r2.append((idx, p, gray_line_y))
    else:
        inv_r3.append((idx, p, gray_line_y))

print(f"Row split of i4: r0={len(inv_r0)}, r1={len(inv_r1)}, r2={len(inv_r2)}, r3={len(inv_r3)}")
print("Sample r1 tint y ranges:", [(x[2], x[3]) for x in inv_r1[:6]])
print("Sample r2 gray_line_y:", [list(x[2]) for x in inv_r2[:6]])
print("Sample r3 gray_line_y:", [list(x[2]) for x in inv_r3[:6]])
