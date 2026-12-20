import numpy as np

data = np.load("pieces_extracted.npz")
raw = data["raw"]
clean = data["clean"]
is_bot = data["is_bottom"]

doodle_palette = np.array([
    [2, 181, 254],   # golden-orange
    [141, 156, 40],  # teal-green
    [253, 134, 57],  # sky-blue
    [236, 56, 130],  # purple
    [82, 69, 38],    # dark slate-teal marker
    [69, 56, 230],   # coral-red
    [96, 162, 245],  # peach
    [5, 85, 250],    # bright orange
], dtype=np.float32)

invoice_colors = np.array([
    [246, 238, 232], # light-blue fill
    [10, 214, 255],  # header yellow
    [121, 78, 31],   # header navy
    [28, 0, 172],    # dark red?
], dtype=np.float32)

cat = [] # 'letter', 'blank', 'doodle', 'invoice', 'photo', 'ambig'
ambig_list = []

for i in range(len(raw)):
    L = 312 if is_bot[i] else 320
    sub = raw[i, 2:L-2, 2:30, :].astype(np.float32)
    if (np.max(np.abs(sub - np.array([238.0, 248.0, 255.0])), axis=2) <= 3.5).mean() > 0.15:
        cat.append('letter')
        continue
    sub_in = raw[i, 1:L-1, 1:31, :]
    if sub_in.min() >= 250 and (np.max(255 - sub_in, axis=2) > 5).mean() == 0:
        cat.append('blank')
        continue

    # Non-white pixels:
    nw_mask = np.max(255.0 - sub, axis=2) > 7.0
    wf = 1.0 - nw_mask.mean()
    nw = sub[nw_mask]

    # Distance of nw pixels to doodle_palette vs invoice_colors vs neutral gray (|R-G|<=5 & |G-B|<=5)
    d_dood = np.min(np.max(np.abs(nw[:, None, :] - doodle_palette[None, :, :]), axis=2), axis=1)
    d_inv = np.min(np.max(np.abs(nw[:, None, :] - invoice_colors[None, :, :]), axis=2), axis=1)
    is_gray = (np.max(nw, axis=1) - np.min(nw, axis=1)) <= 7.0

    # Notice anti-aliased doodle strokes on white (255,255,255) lie on the line segment between white and doodle_palette!
    # Check distance to line segment [255,255,255] -> c for each c in doodle_palette!
    v_w = 255.0 - nw # (K, 3)
    v_d = 255.0 - doodle_palette # (8, 3)
    v_d_norm2 = np.sum(v_d**2, axis=1) # (8,)
    # t = (v_w @ v_d.T) / v_d_norm2
    t = np.clip((v_w @ v_d.T) / v_d_norm2[None, :], 0.0, 1.1) # (K, 8)
    resid_dood = np.min(np.linalg.norm(v_w[:, None, :] - t[:, :, None] * v_d[None, :, :], axis=2), axis=1)
    dood_line_frac = (resid_dood < 10.0).mean()
    dood_exact_frac = (d_dood < 10.0).mean()

    v_i = 255.0 - invoice_colors
    v_i_norm2 = np.sum(v_i**2, axis=1)
    ti = np.clip((v_w @ v_i.T) / v_i_norm2[None, :], 0.0, 1.1)
    resid_inv = np.min(np.linalg.norm(v_w[:, None, :] - ti[:, :, None] * v_i[None, :, :], axis=2), axis=1)
    inv_exact_frac = (d_inv < 10.0).mean()
    inv_or_gray_frac = ((resid_inv < 8.0) | is_gray).mean()

    # Check 1px horizontal table lines (very diagnostic of Invoice!)
    row_med = np.median(sub, axis=1) # (L-4, 3)
    has_hrule = ((255.0 - row_med[:, 0] > 15) & (np.max(row_med, axis=1) - np.min(row_med, axis=1) < 8)).any()

    # Photographic texture check: non-white region has many distinct non-gray colors NOT on doodle/invoice rays
    if wf < 0.08 and inv_exact_frac < 0.3 and dood_exact_frac < 0.3:
        cat.append('photo')
    elif dood_exact_frac > 0.15 or (dood_line_frac > 0.85 and not is_gray.all() and inv_exact_frac < 0.05):
        cat.append('doodle')
    elif inv_exact_frac > 0.10 or has_hrule:
        cat.append('invoice')
    elif wf < 0.65 and dood_line_frac < 0.5 and inv_or_gray_frac < 0.7:
        cat.append('photo')
    else:
        cat.append('ambig')
        ambig_list.append((i, wf, len(nw), dood_line_frac, inv_or_gray_frac, is_gray.mean()))

from collections import Counter
cat = np.array(cat)
for c_name in ['letter', 'doodle', 'invoice', 'photo', 'ambig', 'blank']:
    m = (cat == c_name)
    print(f"{c_name:8s}: total={m.sum():4d} (reg={(m & ~is_bot).sum():3d}, bot={(m & is_bot).sum():3d})")

print(f"\nSample ambig pieces ({len(ambig_list)} total) - likely pure gray text/shadow on white (Invoice text vs Photo caption/shadow!):")
for x in ambig_list[:15]:
    print(f"  idx={x[0]:4d} bot={is_bot[x[0]]} wf={x[1]:.3f} nw_px={x[2]:4d} dood_ray={x[3]:.2f} inv_gray={x[4]:.2f} gray={x[5]:.2f}")
