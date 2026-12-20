import numpy as np
import cv2

data = np.load("pieces_extracted.npz")
raw = data["raw"].astype(np.float32)
clean = data["clean"].astype(np.float32)
is_bot = data["is_bottom"]

doodle_palette = np.array([
    [2, 181, 254], [141, 156, 40], [253, 134, 57], [236, 56, 130],
    [82, 69, 38], [69, 56, 230], [96, 162, 245], [5, 85, 250],
], dtype=np.float32)

invoice_colors = np.array([
    [246, 238, 232], [10, 214, 255], [121, 78, 31], [28, 0, 172],
], dtype=np.float32)

# Let's inspect all non-letter, non-blank pieces that are ONLY neutral gray on white!
# Wait: how does Photograph's drop-shadow / caption differ from Invoice's gray text / table rules?
# 1) Drop shadow is a smooth gradient (width ~10-20px of very light gray 220..253)!
# 2) Invoice horizontal table rules are 1-2px sharp lines at specific y, whereas photo drop shadow is 10-20px wide smooth blur!
# Let's inspect all bottom pieces (L=312) that are NOT letter, NOT blank, NOT doodle!
other_bot = []
for i in range(len(raw)):
    if not is_bot[i]: continue
    L = 312
    sub = raw[i, 2:L-2, 2:30, :]
    if (np.max(np.abs(sub - np.array([238.0, 248.0, 255.0])), axis=2) <= 3.5).mean() > 0.15:
        continue
    sub_in = raw[i, 1:L-1, 1:31, :]
    if sub_in.min() >= 250 and (np.max(255 - sub_in, axis=2) > 5).mean() == 0:
        continue
    nw = sub[np.max(255.0 - sub, axis=2) > 7.0]
    if len(nw) > 0:
        d_dood = np.min(np.max(np.abs(nw[:, None, :] - doodle_palette[None, :, :]), axis=2), axis=1)
        v_w = 255.0 - nw
        v_d = 255.0 - doodle_palette
        t = np.clip((v_w @ v_d.T) / np.sum(v_d**2, axis=1)[None, :], 0.0, 1.1)
        resid_dood = np.min(np.linalg.norm(v_w[:, None, :] - t[:, :, None] * v_d[None, :, :], axis=2), axis=1)
        is_gray = (np.max(nw, axis=1) - np.min(nw, axis=1)) <= 7.0
        if (d_dood < 10.0).mean() > 0.15 or ((resid_dood < 10.0).mean() > 0.85 and not is_gray.all()):
            continue
    other_bot.append(i)

print("Non-letter, non-blank, non-doodle bottom pieces:", len(other_bot), "(plus 19 blank bottom = ", len(other_bot)+19, "; 2 pages * 54 = 108!)")
# Save a montage of ALL 90 `other_bot` pieces so we can see Photo bottom vs Invoice bottom with 100% clarity!
mont = np.full((3 * 316, 32 * 36, 3), 180, dtype=np.uint8)
for k, idx in enumerate(other_bot):
    r_m, c_m = divmod(k, 32)
    mont[r_m*316+2:r_m*316+314, c_m*36+2:c_m*36+34] = clean[idx, :312].astype(np.uint8)
cv2.imwrite("other_bot_montage.png", mont)
print("Saved other_bot_montage.png")
