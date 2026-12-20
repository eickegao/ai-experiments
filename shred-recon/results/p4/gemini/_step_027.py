import numpy as np

data = np.load("pieces_extracted.npz")
clean = data["clean"]
raw = data["raw"]
is_bot = data["is_bottom"]

# Identify the 378 cream letter pieces first
has_cream = np.zeros(len(raw), dtype=np.float32)
blank_white = np.zeros(len(raw), dtype=bool)
nonwhite_frac = np.zeros(len(raw), dtype=np.float32)

for i in range(len(raw)):
    L = 312 if is_bot[i] else 320
    # Check inner [2:L-2, 2:30] on raw (avoiding the 1px anti-aliased wood border!)
    sub = raw[i, 2:L-2, 2:30, :]
    d_cream = np.max(np.abs(sub.astype(int) - np.array([238, 248, 255])), axis=2)
    has_cream[i] = (d_cream <= 3).mean()
    
    # Also check FULL clean crop [0:L, 0:32] for blank white!
    # Wait: on raw[1:L-1, 1:31], pure white piece has max diff from 255 <= 2 everywhere!
    sub_inner = raw[i, 1:L-1, 1:31, :]
    min_val = sub_inner.min()
    d_w = 255 - sub_inner
    nonwhite_frac[i] = (np.max(d_w, axis=2) > 5).mean()
    if min_val >= 250 and nonwhite_frac[i] == 0:
        blank_white[i] = True

is_letter = has_cream > 0.15
print("Letter pieces:", is_letter.sum(), "(bot:", (is_letter & is_bot).sum(), ")")
print("Blank white pieces (not letter):", (blank_white & ~is_letter).sum(),
      "(regular:", (blank_white & ~is_letter & ~is_bot).sum(),
      ", bot:", (blank_white & ~is_letter & is_bot).sum(), ")")
print("Non-blank white-page pieces:", (~is_letter & ~blank_white).sum(),
      "(regular:", (~is_letter & ~blank_white & ~is_bot).sum(),
      ", bot:", (~is_letter & ~blank_white & is_bot).sum(), ")")
