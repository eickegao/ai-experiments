import numpy as np
from collections import Counter

data = np.load("pieces_extracted.npz")
clean = data["clean"]
raw = data["raw"]
is_bot = data["is_bottom"]

# Use RAW interior pixels [6:L-6, 4:28, :] (completely untouched by any border unmixing!) to check exact paper RGBs!
# For each piece, find the most frequent exact BGR triplet (or 90th percentile BGR)
modes = []
p95 = np.zeros((len(raw), 3), dtype=np.float32)
has_pure_255 = np.zeros(len(raw), dtype=np.float32)
has_cream = np.zeros(len(raw), dtype=np.float32)

for i in range(len(raw)):
    L = 312 if is_bot[i] else 320
    sub = raw[i, 6:L-6, 4:28, :].reshape(-1, 3)
    p95[i] = np.percentile(sub, 95, axis=0)
    # Check exact background colors!
    # Notice after rotation + inverse bilinear warp, constant paper color stays exact!
    # Let's check fraction near (255,255,255), near (238,248,255), or other paper tints!
    d_white = np.max(np.abs(sub.astype(int) - np.array([255, 255, 255])), axis=1)
    d_cream = np.max(np.abs(sub.astype(int) - np.array([238, 248, 255])), axis=1)
    has_pure_255[i] = (d_white <= 2).mean()
    has_cream[i] = (d_cream <= 3).mean()
    # Also record median of top-20% brightest pixels
    bright = sub[sub.sum(axis=1) >= np.percentile(sub.sum(axis=1), 80)]
    modes.append(tuple(np.round(np.median(bright, axis=0)).astype(int)))

print("Top 30 bright-pixel median BGRs across all 1512 pieces:")
for col, cnt in Counter(modes).most_common(30):
    print(f"  BGR={col}: {cnt} pieces")

cream_mask = has_cream > 0.15
print(f"\nCream pieces (has_cream > 0.15): {cream_mask.sum()}, bottom among them: {(cream_mask & is_bot).sum()}")
print(f"Pure white pieces (has_pure_255 > 0.05): {(has_pure_255 > 0.05).sum()}, bottom among them: {((has_pure_255 > 0.05) & is_bot).sum()}")
print(f"Neither cream nor pure_255 (>0.05): {(~cream_mask & (has_pure_255 <= 0.05)).sum()}, bottom among them: {(~cream_mask & (has_pure_255 <= 0.05) & is_bot).sum()}")
