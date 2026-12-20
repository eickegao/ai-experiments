import numpy as np
from collections import Counter

data = np.load("pieces_extracted.npz")
raw = data["raw"]
clean = data["clean"]
is_bot = data["is_bottom"]

is_letter = np.zeros(len(raw), dtype=bool)
is_blank = np.zeros(len(raw), dtype=bool)
for i in range(len(raw)):
    L = 312 if is_bot[i] else 320
    sub = raw[i, 2:L-2, 2:30, :]
    if (np.max(np.abs(sub.astype(int) - np.array([238, 248, 255])), axis=2) <= 3).mean() > 0.15:
        is_letter[i] = True
        continue
    sub_in = raw[i, 1:L-1, 1:31, :]
    if sub_in.min() >= 250 and (np.max(255 - sub_in, axis=2) > 5).mean() == 0:
        is_blank[i] = True

rem_idx = np.where(~is_letter & ~is_blank)[0]

# Find the exact discrete flat RGB colors (quantized by 4) across ALL white-background pieces (white_frac > 0.4)!
flat_colors = Counter()
for idx in rem_idx:
    L = 312 if is_bot[idx] else 320
    sub = raw[idx, 3:L-3, 3:29, :].astype(int)
    wf = (np.max(255 - sub, axis=2) <= 3).mean()
    if wf < 0.35:
        continue
    # Find pixels with low local gradient (interior of flat strokes/fills, not anti-aliased edge)
    gx = np.max(np.abs(sub[:, 1:] - sub[:, :-1]), axis=2)
    gy = np.max(np.abs(sub[1:, :] - sub[:-1, :]), axis=2)
    flat_mask = (gx[:-1, :] <= 3) & (gy[:, :-1] <= 3) & (np.max(255 - sub[:-1, :-1], axis=2) > 8)
    pts = sub[:-1, :-1][flat_mask]
    for p in pts:
        q = tuple((p // 4) * 4)
        flat_colors[q] += 1

print("Top 35 flat non-white BGR colors (quantized by 4) on white-bg pieces:")
for col, cnt in flat_colors.most_common(35):
    print(f"  BGR={col}: {cnt} px")
