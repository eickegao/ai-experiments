import numpy as np
import cv2

# First apply the exact verified column permutation to page1.png!
page1 = cv2.imread("page1.png")
def permute_row_cols(img, y0, y1, col_perm):
    cols = [img[y0:y1, c*96:(c+1)*96].copy() for c in range(18)]
    img[y0:y1, :] = np.concatenate([cols[c] for c in col_perm], axis=1)

# Note: pos p corresponds to col = p + 1!
# Row 0: pos [11, 13, 12, 9, 10] -> cols [12, 14, 13, 10, 11] at cols 10..14
permute_row_cols(page1, 0, 480, list(range(10)) + [12, 14, 13, 10, 11] + [15, 16, 17])
# Row 1: pos [12, 13, 10, 11] -> cols [13, 14, 11, 12] at cols 11..14
permute_row_cols(page1, 480, 960, list(range(11)) + [13, 14, 11, 12] + [15, 16, 17])
# Row 4: pos [2,3] moved after pos 10 -> cols [3,4] moved after col 11
permute_row_cols(page1, 1920, 2232, [0, 1, 2] + list(range(5, 12)) + [3, 4] + list(range(12, 18)))
cv2.imwrite("page1.png", page1)
print("page1.png 90/90 perfected!")

# Now analyze the remaining 216 (480px) + 54 (312px) white-background pieces!
data = np.load("pieces.npz")
p480 = data["patches_480"]
p312 = data["patches_312"]

def is_cream(p):
    interior = p[2:-2, 2:-2]
    m = (np.abs(interior[:,:,0].astype(int) - 238) <= 3) & \
        (np.abs(interior[:,:,1].astype(int) - 248) <= 3) & \
        (np.abs(interior[:,:,2].astype(int) - 255) <= 3)
    return m.mean() > 0.2

w480 = p480[[not is_cream(p) for p in p480]] # (216, 480, 96, 3)
w312 = p312[[not is_cream(p) for p in p312]] # (54, 312, 96, 3)

# Let's inspect color & texture features of w480 and w312 to see how Invoice, Photo, and Doodle differ!
# Let's render a thumbnail contact sheet of all 216 w480 and 54 w312 pieces, AND print color stats!
def analyze_white_pool(patches, name):
    n_blank = 0
    n_photo_like = 0
    n_doodle_colors = 0
    n_invoice_like = 0
    for i, p in enumerate(patches):
        sub = p[2:-2, 2:-2].astype(int)
        non_white = (255 - sub).max(axis=2) > 5
        if non_white.sum() == 0:
            n_blank += 1
            continue
        # Check fraction of non-white area! A photograph covers a dense continuous rectangle (say >25% of piece has continuous tone)!
        # Wait: invoice header also has a solid dark blue bar! Let's check exact RGB of invoice blue vs doodle vs photo!
        nw_pix = sub[non_white]
        # Saturation / chroma: max(R,G,B) - min(R,G,B)
        chroma = nw_pix.max(axis=1) - nw_pix.min(axis=1)
        high_chroma = (chroma > 40).mean()
    print(f"{name}: total={len(patches)}, pure_blank={n_blank}")

analyze_white_pool(w480, "w480")
analyze_white_pool(w312, "w312")

# Let's find the most frequent non-white colors across w480!
sub_all = w480[:, 2:-2, 2:-2, :].reshape(-1, 3)
nw_mask = (255 - sub_all).max(axis=1) > 15
nw_sample = sub_all[nw_mask][::20] # subsample
# Quantize by 16
q = (nw_sample // 16) * 16
uniq, cnts = np.unique(q, axis=0, return_counts=True)
order = np.argsort(-cnts)
print("Top quantized BGR colors in w480:")
for u, c in zip(uniq[order[:25]], cnts[order[:25]]):
    print(f"  BGR ~ {u}: {c}")
