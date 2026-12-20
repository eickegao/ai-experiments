import numpy as np
import cv2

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

# Let's inspect exact colors of Invoice vs Doodle vs Photo!
# Wait: on digital synthetic pages:
# - Invoice likely uses a small set of EXACT flat UI colors (navy header, light-blue zebra stripes, gray borders, dark gray/black anti-aliased text)!
# - Doodle likely uses a set of EXACT marker stroke colors (anti-aliased against white [255,255,255])!
# - Photograph has natural photographic noise/texture across thousands of distinct colors in contiguous 2D blocks!
def inspect_piece_features(patches, label):
    # Find exact most frequent BGR triplets (unquantized!)
    all_pix = patches[:, 2:-2, 2:-2, :].reshape(-1, 3)
    nw = all_pix[(255 - all_pix).max(axis=1) > 3]
    uniq, cnts = np.unique(nw, axis=0, return_counts=True)
    order = np.argsort(-cnts)
    print(f"=== {label} Top 25 EXACT non-white BGR colors ===")
    for u, c in zip(uniq[order[:25]], cnts[order[:25]]):
        print(f"  BGR {u}: {c}")

inspect_piece_features(w480, "w480")
inspect_piece_features(w312, "w312")
