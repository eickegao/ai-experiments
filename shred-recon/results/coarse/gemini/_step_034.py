import numpy as np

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

doodle_colors = np.array([
    [10, 214, 255], [3, 183, 255], [143, 157, 42], [236, 56, 131],
    [83, 70, 38], [70, 57, 230], [255, 134, 58], [7, 86, 251], [97, 162, 244]
])
invoice_colors = np.array([
    [121, 78, 31], [245, 238, 232], [34, 34, 34], [0, 0, 0], [210, 210, 210]
])

def classify_white(patches, label):
    counts = {"blank": 0, "doodle": 0, "invoice": 0, "photo": 0, "ambig": 0}
    ambig_list = []
    for i, p in enumerate(patches):
        sub = p[2:-2, 2:-2].astype(int) # (H-4, 92, 3)
        nw_mask = (255 - sub).max(axis=2) > 4
        n_nw = nw_mask.sum()
        if n_nw == 0:
            counts["blank"] += 1
            continue
        pix = sub[nw_mask] # (K, 3)
        # Check exact match (within +-2) to doodle_colors or invoice_colors
        d_match = (np.abs(pix[:, None, :] - doodle_colors[None, :, :]).max(axis=2) <= 2).any(axis=1).sum()
        i_match = (np.abs(pix[:, None, :] - invoice_colors[None, :, :]).max(axis=2) <= 2).any(axis=1).sum()
        # Check grayscale fraction (R==G==B within +-2, typical of anti-aliased black/gray text on white!)
        gray_frac = ((np.abs(pix[:,0] - pix[:,1]) <= 2) & (np.abs(pix[:,1] - pix[:,2]) <= 2)).mean()
        
        if d_match >= 10 and i_match < 10:
            counts["doodle"] += 1
        elif (i_match >= 10 or gray_frac > 0.92) and d_match < 10:
            # Wait: photo caption might also be grayscale text! Let's check!
            counts["invoice"] += 1
            if i_match < 10:
                ambig_list.append((i, "gray_only", n_nw, d_match, i_match, round(gray_frac, 3), pix.min(axis=0)))
        elif d_match < 10 and i_match < 10 and gray_frac < 0.7:
            counts["photo"] += 1
        else:
            counts["ambig"] += 1
            ambig_list.append((i, "other", n_nw, d_match, i_match, round(gray_frac, 3), pix.min(axis=0)))
    print(f"{label} classification:", counts)
    for a in ambig_list:
        print("  note:", a)

classify_white(w480, "w480")
classify_white(w312, "w312")
