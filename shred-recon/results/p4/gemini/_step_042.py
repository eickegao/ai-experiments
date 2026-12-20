import numpy as np
import cv2
from scipy.ndimage import gaussian_filter1d
from scipy.optimize import linear_sum_assignment

data = np.load("pieces_extracted.npz")
raw = data["raw"].astype(np.float32)
clean = data["clean"].astype(np.float32)
is_bot = data["is_bottom"]

def flip_p(arr, L):
    out = arr.copy()
    out[:L] = arr[:L][::-1, ::-1]
    return out

# Classify pieces cleanly first so we grab ALL Photograph pieces!
doodle_palette = np.array([
    [2, 181, 254], [141, 156, 40], [253, 134, 57], [236, 56, 130],
    [82, 69, 38], [69, 56, 230], [96, 162, 245], [5, 85, 250],
], dtype=np.float32)
invoice_colors = np.array([
    [246, 238, 232], [10, 214, 255], [121, 78, 31], [28, 0, 172],
], dtype=np.float32)

is_letter = np.zeros(len(raw), dtype=bool)
is_blank = np.zeros(len(raw), dtype=bool)
is_doodle = np.zeros(len(raw), dtype=bool)
is_invoice = np.zeros(len(raw), dtype=bool)

for i in range(len(raw)):
    L = 312 if is_bot[i] else 320
    sub = raw[i, 2:L-2, 2:30, :]
    if (np.max(np.abs(sub - np.array([238.0, 248.0, 255.0])), axis=2) <= 3.5).mean() > 0.15:
        is_letter[i] = True; continue
    sub_in = raw[i, 1:L-1, 1:31, :]
    if sub_in.min() >= 250 and (np.max(255 - sub_in, axis=2) > 5).mean() == 0:
        is_blank[i] = True; continue

    nw = sub[np.max(255.0 - sub, axis=2) > 7.0]
    wf = 1.0 - len(nw) / float((L-4)*28)
    d_dood = np.min(np.max(np.abs(nw[:, None, :] - doodle_palette[None, :, :]), axis=2), axis=1)
    v_w = 255.0 - nw
    v_d = 255.0 - doodle_palette
    t = np.clip((v_w @ v_d.T) / np.sum(v_d**2, axis=1)[None, :], 0.0, 1.1)
    resid_dood = np.min(np.linalg.norm(v_w[:, None, :] - t[:, :, None] * v_d[None, :, :], axis=2), axis=1)
    is_gray = (np.max(nw, axis=1) - np.min(nw, axis=1)) <= 7.0
    if wf > 0.15 and ((d_dood < 10.0).mean() > 0.15 or ((resid_dood < 10.0).mean() > 0.85 and not is_gray.all())):
        is_doodle[i] = True; continue

    # For bottom pieces: Invoice Row 6 has the navy horizontal bar BGR=(121,78,31)!
    d_inv = np.min(np.max(np.abs(nw[:, None, :] - invoice_colors[None, :, :]), axis=2), axis=1)
    if L == 312:
        if (d_inv < 15.0).sum() > 20:
            is_invoice[i] = True
        continue

    # For regular pieces (L=320):
    # Invoice pieces have white_frac > 0.12 (except solid navy/yellow header bar where d_inv < 18 is > 40%!)
    if (d_inv < 16.0).mean() > 0.12 and wf > 0.10:
        is_invoice[i] = True; continue
    if wf <= 0.10 and (d_inv < 18.0).mean() > 0.35:
        is_invoice[i] = True; continue
    # Check 1-2px sharp horizontal grey table line on white piece (wf > 0.60) WITHOUT continuous photo border!
    # Notice photo left/right border pieces have ONE side (left or right) continuous photo/shadow for ALL 320 rows!
    col_nw = (np.max(255.0 - raw[i, 10:L-10, 1:31, :], axis=2) > 6.0).mean(axis=0) # (30,)
    # On a photo vertical frame/shadow piece, at least one column is non-white across >85% of height (or top/bottom photo row has >85% across width!)
    row_nw = (np.max(255.0 - raw[i, 1:L-1, 2:30, :], axis=2) > 6.0).mean(axis=1) # (L-2,)
    is_photo_top_or_full = (wf < 0.10) or ((row_nw[:40].mean() > 0.85) and (row_nw[-60:].mean() < 0.10)) or ((row_nw[-40:].mean() > 0.85) and (row_nw[:60].mean() < 0.10))
    is_photo_side = (wf > 0.10) and ((col_nw[:3].mean() > 0.85 and col_nw[-5:].mean() < 0.05) or (col_nw[-3:].mean() > 0.85 and col_nw[:5].mean() < 0.05))
    if not is_photo_top_or_full and not is_photo_side and wf > 0.55:
        is_invoice[i] = True

is_photo = ~is_letter & ~is_blank & ~is_doodle & ~is_invoice
print(f"Counts -> Letter:{is_letter.sum()}, Doodle:{is_doodle.sum()} (bot {(is_doodle&is_bot).sum()}), Invoice:{is_invoice.sum()} (bot {(is_invoice&is_bot).sum()}), Photo:{is_photo.sum()} (bot {(is_photo&is_bot).sum()}), Blank:{is_blank.sum()} (bot {(is_blank&is_bot).sum()})")

# Inspect Photo pieces structure!
ph_reg = np.where(is_photo & ~is_bot)[0]
ph_bot = np.where(is_photo & is_bot)[0]
print(f"Photo regular: {len(ph_reg)}, Photo bottom: {len(ph_bot)}")

# Classify ph_reg into:
# - Row 0 (top white margin + bottom photo!)
# - Solid interior photo (Rows 1..5 interior columns)
# - Side frame/shadow pieces of Rows 1..5 (one vertical edge white, other vertical edge photo/shadow)
r0_cand = [] # (idx, flip)
side_L_cand = [] # white on left, photo on right -> left frame edge!
side_R_cand = [] # photo/shadow on left, white on right -> right frame edge!
solid_cand = []

for idx in ph_reg:
    sub = raw[idx, :320, 1:31, :]
    row_w = (np.max(255.0 - sub, axis=2) <= 4.0).mean(axis=1) # (320,) fraction of pure white per row
    col_w = (np.max(255.0 - sub, axis=2) <= 4.0).mean(axis=0) # (30,) fraction of pure white per col
    # Check if top ~150px is pure white and bottom ~100px is non-white (or vice-versa = flipped Row 0!)
    if row_w[:80].mean() > 0.90 and row_w[-80:].mean() < 0.25:
        r0_cand.append((idx, False))
    elif row_w[-80:].mean() > 0.90 and row_w[:80].mean() < 0.25:
        r0_cand.append((idx, True))
    elif col_w[:4].mean() > 0.85 and col_w[-4:].mean() < 0.15:
        side_L_cand.append((idx, False)) # Wait: could a flipped side_R look like side_L! YES! Flipped 180° turns right-white into left-white!
    elif col_w[-4:].mean() > 0.85 and col_w[:4].mean() < 0.15:
        side_R_cand.append((idx, False))
    else:
        solid_cand.append(idx)

print(f"Photo breakdown -> Row0_top:{len(r0_cand)}, side_L_raw:{len(side_L_cand)}, side_R_raw:{len(side_R_cand)}, solid:{len(solid_cand)}")
# Also check Row 0 transition y where photo starts!
if len(r0_cand) > 0:
    idx0, fl0 = r0_cand[len(r0_cand)//2]
    cr0 = flip_p(raw[idx0], 320) if fl0 else raw[idx0]
    rw0 = (np.max(255.0 - cr0[:, 2:30, :], axis=2) <= 4.0).mean(axis=1)
    y_start = np.where(rw0 < 0.5)[0][0]
    print(f"Sample Row 0 photo starts at y = {y_start}")
