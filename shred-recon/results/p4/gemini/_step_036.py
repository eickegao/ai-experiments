import numpy as np
import cv2
import json

# Save partial answers immediately!
with open("answers.json", "r") as f:
    ans = json.load(f)
ans["letter_sender"] = "Barnaby"
ans["letter_meeting_place"] = "the old lighthouse"
ans["letter_meeting_time"] = "Saturday at 6:40 in the evening"
ans["letter_password"] = "MOONBEAM"
with open("answers.json", "w") as f:
    json.dump(ans, f, indent=2)

data = np.load("pieces_extracted.npz")
clean = data["clean"]
raw = data["raw"]
is_bot = data["is_bottom"]

# Exclude the 378 letter pieces
is_letter = np.zeros(len(raw), dtype=bool)
is_blank_white = np.zeros(len(raw), dtype=bool)

for i in range(len(raw)):
    L = 312 if is_bot[i] else 320
    sub = raw[i, 2:L-2, 2:30, :]
    if (np.max(np.abs(sub.astype(int) - np.array([238, 248, 255])), axis=2) <= 3).mean() > 0.15:
        is_letter[i] = True
        continue
    sub_in = raw[i, 1:L-1, 1:31, :]
    if sub_in.min() >= 250 and (np.max(255 - sub_in, axis=2) > 5).mean() == 0:
        is_blank_white[i] = True

rem_idx = np.where(~is_letter & ~is_blank_white)[0]
print("Remaining non-blank pieces:", len(rem_idx), "of which bottom:", is_bot[rem_idx].sum())

# Let's inspect visual features of rem_idx to see how Invoice, Photo, and Doodle differ!
# Think:
# 1) Photograph: continuous-tone photographic region (high pixel-to-pixel gradient / rich color histogram without pure (255,255,255), OR half white border + half continuous photo, OR bottom caption!)
# 2) Invoice: crisp digital typography, horizontal grey table rules, navy header BGR=(121,78,31), yellow bar BGR=(10,214,255), grey fill boxes!
# 3) Doodle: crayon/marker strokes of specific bright saturated colors + box + child's handwriting on pure white background!

# Let's sample colors and fraction of pure white (max|255-BGR|<=2) on rem_idx!
white_frac = np.zeros(len(rem_idx))
sat_frac = np.zeros(len(rem_idx))
navy_frac = np.zeros(len(rem_idx))
yellow_frac = np.zeros(len(rem_idx))
gray_only = np.zeros(len(rem_idx), dtype=bool)

nonwhite_colors = []
for k, idx in enumerate(rem_idx):
    L = 312 if is_bot[idx] else 320
    sub = raw[idx, 2:L-2, 2:30, :].astype(int)
    wf = (np.max(255 - sub, axis=2) <= 3).mean()
    white_frac[k] = wf
    nonw = sub[np.max(255 - sub, axis=2) > 8]
    if len(nonw) > 0:
        spread = np.max(nonw, axis=1) - np.min(nonw, axis=1)
        sat_frac[k] = (spread > 25).mean()
        gray_only[k] = (spread <= 15).all()
        navy_frac[k] = (np.max(np.abs(nonw - np.array([121, 78, 31])), axis=1) < 20).mean()
        yellow_frac[k] = (np.max(np.abs(nonw - np.array([10, 214, 255])), axis=1) < 25).mean()

print("Pieces with white_frac < 0.05 (solid non-white):", (white_frac < 0.05).sum())
print("Pieces with white_frac in [0.05, 0.50]:", ((white_frac >= 0.05) & (white_frac < 0.50)).sum())
print("Pieces with white_frac >= 0.50:", (white_frac >= 0.50).sum())
print("Pieces with gray_only (only grey/black text/lines on white):", gray_only.sum())
print("Pieces with navy or yellow header colors:", ((navy_frac > 0.05) | (yellow_frac > 0.05)).sum())

# Save a visual montage of 90 random non-blank pieces sorted by white_frac so we can SEE Invoice vs Photo vs Doodle!
order = np.argsort(white_frac)
sample_idxs = rem_idx[order[::max(1, len(rem_idx)//90)][:90]]
mont = np.full((3 * 324, 30 * 36, 3), 200, dtype=np.uint8)
for s_i, idx in enumerate(sample_idxs):
    r_m, c_m = divmod(s_i, 30)
    L = 312 if is_bot[idx] else 320
    mont[r_m*324 + 2 : r_m*324 + 2 + L, c_m*36 + 2 : c_m*36 + 34] = clean[idx, :L]
cv2.imwrite("rem_montage.png", mont)
print("Saved rem_montage.png")
