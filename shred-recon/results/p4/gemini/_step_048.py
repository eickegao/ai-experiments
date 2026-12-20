import time
t_start = time.time()
import numpy as np
import cv2
from scipy.optimize import linear_sum_assignment
from scipy.ndimage import gaussian_filter1d

data = np.load("pieces_extracted.npz")
raw = data["raw"].astype(np.float32)
clean = data["clean"].astype(np.float32)
is_bot = data["is_bottom"]

def flip_p(arr, L):
    out = arr.copy()
    out[:L] = arr[:L][::-1, ::-1]
    return out

def fast_open_tsp(C):
    M = C.shape[0]
    if M <= 1: return list(range(M))
    in_d = [0]*M; out_d = [0]*M; nxt = {}; prv = {}
    head = list(range(M)); tail = list(range(M))
    rmin = C.min(axis=1); cmin = C.min(axis=0)
    edges = [(float(C[u, v] - 0.25*(rmin[u] + cmin[v])), u, v) for u in range(M) for v in range(M) if u != v]
    edges.sort()
    cnt = 0
    for _, u, v in edges:
        if out_d[u] or in_d[v] or head[u] == v: continue
        out_d[u] = 1; in_d[v] = 1; nxt[u] = v; prv[v] = u
        hu, tv = head[u], tail[v]
        x = v
        while x in nxt: head[x] = hu; x = nxt[x]
        head[x] = hu
        x = u
        while x in prv: tail[x] = tv; x = prv[x]
        tail[x] = tv
        cnt += 1
        if cnt == M - 1: break
    start = [k for k in range(M) if in_d[k] == 0][0]
    seq = [start]
    while seq[-1] in nxt: seq.append(nxt[seq[-1]])
    for _ in range(6):
        moved = False
        for bsize in [1, 2, 3, 5, 8]:
            if bsize >= M: continue
            for i in range(M - bsize + 1):
                blk = seq[i:i+bsize]
                rem = seq[:i] + seq[i+bsize:]
                base_c = sum(float(C[seq[k], seq[k+1]]) for k in range(M - 1))
                rem_c = sum(float(C[rem[k], rem[k+1]]) for k in range(len(rem) - 1))
                blk_c = sum(float(C[blk[k], blk[k+1]]) for k in range(bsize - 1))
                best_j = -1; best_nc = base_c - 0.05
                for j in range(len(rem) + 1):
                    nc = rem_c + blk_c
                    if 0 < j < len(rem): nc -= float(C[rem[j-1], rem[j]])
                    if j > 0: nc += float(C[rem[j-1], blk[0]])
                    if j < len(rem): nc += float(C[blk[-1], rem[j]])
                    if nc < best_nc:
                        best_nc = nc; best_j = j
                if best_j != -1:
                    seq = rem[:best_j] + blk + rem[best_j:]
                    moved = True; break
            if moved: break
        if not moved: break
    return seq

def lr_cost_mat(crops, L):
    M = len(crops)
    if M == 0: return np.zeros((0, 0), dtype=np.float32)
    R_b = gaussian_filter1d(crops[:, :L, 31, :], 1.0, axis=1)
    L_b = gaussian_filter1d(crops[:, :L, 0, :], 1.0, axis=1)
    # Add ink-overlap bonus against white/cream median so matching strokes strongly attract!
    med = np.median(R_b, axis=0, keepdims=True)
    iR = np.linalg.norm(R_b - med, axis=2)
    iL = np.linalg.norm(L_b - med, axis=2)
    C = np.zeros((M, M), dtype=np.float32)
    for i in range(M):
        d = np.abs(R_b[i][None] - L_b).mean(axis=(1, 2))
        ov = np.minimum(iR[i][None], iL).mean(axis=1)
        C[i] = d - 0.45 * ov
        C[i, i] = 1e9
    return C

# --- 1) FIX LETTER Row 0 + Render page2.png cleanly ---
lsol = np.load("letter_solution.npz")
g_idx = lsol["grid_idx"].copy()
g_fl = lsol["grid_flip"].copy()
# Re-orient & order Row 0 of letter so top 120px is blank cream and writing sits in bottom 180px!
r0_idxs = g_idx[0].copy()
r0_nonblank = []
r0_blank = []
for idx in r0_idxs:
    sub = raw[idx, 1:319, 1:31]
    if (np.max(np.abs(sub - np.array([238.0, 248.0, 255.0])), axis=2) <= 3.5).all():
        r0_blank.append(idx)
    else:
        # Upright has ink in y=160..319 and blank cream in y=0..140!
        d_top = np.max(np.abs(sub[:140] - np.array([238.0, 248.0, 255.0])), axis=2).mean()
        d_bot = np.max(np.abs(sub[175:] - np.array([238.0, 248.0, 255.0])), axis=2).mean()
        fl = (d_top > d_bot)
        r0_nonblank.append((idx, fl))

crops_r0 = np.array([flip_p(clean[idx], 320) if fl else clean[idx] for idx, fl in r0_nonblank])
seq_r0 = fast_open_tsp(lr_cost_mat(crops_r0, 320))
# Place r0_nonblank centered/left-aligned starting at c=6, surrounded by r0_blank
new_r0 = [(b, False) for b in r0_blank[:6]] + [r0_nonblank[k] for k in seq_r0] + [(b, False) for b in r0_blank[6:]]
for c in range(54):
    g_idx[0, c], g_fl[0, c] = new_r0[c]

# Also fix Row 6 & Row 5 of letter using Or-opt with stronger ink overlap
for r in [1, 2, 3, 4, 5, 6]:
    L = 312 if r == 6 else 320
    # Re-optimize cols 5..48 (keeping endpoints 4 and 49 fixed, and putting red-line piece at col 5!)
    mid_items = [(g_idx[r, c], g_fl[r, c]) for c in range(4, 50)]
    # Check which piece in mid_items has the vertical red margin line (R-G > 50 across >100 rows!)
    red_k = -1
    for k, (idx, fl) in enumerate(mid_items):
        cr = flip_p(raw[idx], L) if fl else raw[idx]
        if ((cr[:L, :, 2] - cr[:L, :, 1]) > 45).sum() > 150 and ((cr[:L, :, 2] - cr[:L, :, 1]) > 45).any(axis=1).sum() > 200:
            red_k = k; break
    # Keep start=0 (col 4) and end=45 (col 49), run Or-opt with stronger overlap!
    cr_m = np.array([flip_p(clean[idx], L) if fl else clean[idx] for idx, fl in mid_items])
    Cm = lr_cost_mat(cr_m, L)
    # Lock col 4 as start and col 49 as end:
    Cm[:, 0] = 1e9; Cm[45, :] = 1e9
    if red_k not in (-1, 0, 45):
        # Encourage col 4 -> red_k (so red margin line sits at col 5 across ALL rows!)
        Cm[0, red_k] -= 25.0
    seq_m = fast_open_tsp(Cm)
    # Ensure 0 is first and 45 is last if possible
    if seq_m[0] == 0 and seq_m[-1] == 45:
        for c_off, k in enumerate(seq_m):
            g_idx[r, 4 + c_off], g_fl[r, 4 + c_off] = mid_items[k]

page2 = np.zeros((2232, 1728, 3), dtype=np.uint8)
for r in range(7):
    L = 312 if r == 6 else 320
    for c in range(54):
        cr = flip_p(clean[g_idx[r, c]], L) if g_fl[r, c] else clean[g_idx[r, c]]
        page2[r*320:r*320+L, c*32:(c+1)*32] = np.clip(np.round(cr[:L]), 0, 255).astype(np.uint8)
cv2.imwrite("page2.png", page2)
print(f"[{time.time()-t_start:.2f}s] Updated page2.png (Letter)")

# --- 2) SEPARATE DOODLE vs INVOICE (excluding Letter, Blank, and Photo used in photo_sol.npz!) ---
psol = np.load("photo_sol.npz")
used_photo = set(int(x) for x in psol["grid_ph_idx"].ravel() if x >= 0)
used_letter = set(int(x) for x in g_idx.ravel() if x >= 0)

doodle_palette = np.array([
    [2, 181, 254], [141, 156, 40], [253, 134, 57], [236, 56, 130],
    [82, 69, 38], [69, 56, 230], [96, 162, 245], [5, 85, 250],
], dtype=np.float32)
inv_colors = np.array([[246, 238, 232], [10, 214, 255], [121, 78, 31], [28, 0, 172]], dtype=np.float32)

dood_reg, dood_bot = [], []
inv_reg, inv_bot = [], []
blank_reg, blank_bot = [], []

for i in range(len(raw)):
    if i in used_letter or i in used_photo: continue
    L = 312 if is_bot[i] else 320
    sub_in = raw[i, 1:L-1, 1:31]
    if sub_in.min() >= 250 and (np.max(255 - sub_in, axis=2) > 5).mean() == 0:
        (blank_bot if L == 312 else blank_reg).append(i); continue
    sub = raw[i, 2:L-2:2, 2:30:2]
    # Also skip remaining photo frame/shadow pieces (smooth grey shadow strip, or missed Row 0 photo piece!)
    row_w = (np.max(255.0 - raw[i, :L, 2:30], axis=2) <= 5.0).mean(axis=1)
    d_ih = np.min(np.max(np.abs(sub[:, :, None, :] - inv_colors[None, None, :, :]), axis=3), axis=2)
    if L == 320 and (d_ih < 16.0).mean() < 0.15 and ((row_w[:75].mean() > 0.90 and row_w[110:].mean() < 0.15) or (row_w[-75:].mean() > 0.90 and row_w[:-110].mean() < 0.15)):
        continue # leftover photo R0 piece

    nw = sub[np.max(255.0 - sub, axis=2) > 7.0]
    d_dood = np.min(np.max(np.abs(nw[:, None, :] - doodle_palette[None, :, :]), axis=2), axis=1)
    is_gray = (np.max(nw, axis=1) - np.min(nw, axis=1)) <= 8.0
    v_w = 255.0 - nw
    v_d = 255.0 - doodle_palette
    t_proj = np.clip((v_w @ v_d.T) / np.sum(v_d**2, axis=1)[None, :], 0.0, 1.1)
    resid_d = np.min(np.linalg.norm(v_w[:, None, :] - t_proj[:, :, None] * v_d[None, :, :], axis=2), axis=1)

    rmed = np.median(raw[i, 2:L-2, 2:30], axis=1)
    has_navy_bar = (np.max(np.abs(rmed - np.array([121.0, 78.0, 31.0])), axis=1) < 25.0).any()

    if L == 312:
        if has_navy_bar:
            inv_bot.append(i)
        elif (d_dood < 12.0).mean() > 0.10 or ((resid_d < 10.0).mean() > 0.75 and not is_gray.all()):
            dood_bot.append(i)
    else:
        if (d_ih < 15.0).mean() > 0.08 or has_navy_bar or is_gray.mean() > 0.85:
            inv_reg.append(i)
        elif (d_dood < 12.0).mean() > 0.10 or (resid_d < 10.0).mean() > 0.75:
            dood_reg.append(i)
        else:
            inv_reg.append(i)

print(f"[{time.time()-t_start:.2f}s] Inv: reg={len(inv_reg)}, bot={len(inv_bot)} | Dood: reg={len(dood_reg)}, bot={len(dood_bot)}")

# --- 3) SOLVE INVOICE (page1.png) ---
# Helper: greedy horizontal chaining across 2*N oriented pieces into row blocks of max length 50!
def chain_into_rows(reg_idxs, n_rows=6, fixed_r0=None):
    # If fixed_r0 is given as list of (idx, fl), solve r0 directly and chain remaining into n_rows-1 rows!
    rem_idxs = [x for x in reg_idxs if fixed_r0 is None or x not in {p[0] for p in fixed_r0}]
    M = len(rem_idxs)
    # Build 2*M oriented states: 0..M-1 upright, M..2M-1 flipped
    crops2 = np.zeros((2*M, 320, 32, 3), dtype=np.float32)
    for k, idx in enumerate(rem_idxs):
        crops2[k] = clean[idx]
        crops2[M + k] = flip_p(clean[idx], 320)
    R_b = gaussian_filter1d(crops2[:, :, 31, :], 0.9, axis=1)
    L_b = gaussian_filter1d(crops2[:, :, 0, :], 0.9, axis=1)
    iR = np.max(255.0 - R_b, axis=2)
    iL = np.max(255.0 - L_b, axis=2)
    # Vectorized cost (2M x 2M)
    C = np.zeros((2*M, 2*M), dtype=np.float32)
    for u in range(2*M):
        d = np.abs(R_b[u][None] - L_b).mean(axis=(1, 2))
        ov = np.minimum(iR[u][None], iL).mean(axis=1)
        C[u] = d - 0.55 * ov
        C[u, u] = 1e9
        C[u, (u + M) % (2*M)] = 1e9

    rmin = C.min(axis=1); cmin = C.min(axis=0)
    # Only consider top-15 neighbors per node for speed!
    edges = []
    for u in range(2*M):
        top_v = np.argpartition(C[u], min(20, 2*M-1))[:min(20, 2*M-1)]
        for v in top_v:
            if C[u, v] < 1e8:
                edges.append((float(C[u, v] - 0.25*(rmin[u] + cmin[v])), u, int(v)))
    edges.sort()

    in_d = [0]*(2*M); out_d = [0]*(2*M); nxt = {}; prv = {}
    head = list(range(2*M)); tail = list(range(2*M)); clen = [1]*(2*M)
    used_base = set()
    # Wait: only mark base piece used when attached, or keep twinchains mirror-consistent!
    # Simpler: as soon as node u or v enters ANY edge, forbid its twin (u+M)%2M!
    forbidden = set()
    for sc, u, v in edges:
        if u in forbidden or v in forbidden: continue
        if (u % M) == (v % M): continue
        if out_d[u] or in_d[v] or head[u] == v: continue
        hu, tv = head[u], tail[v]
        if clen[hu] + clen[tv] > 48: continue
        # Check no base piece collision between chain hu and chain tv
        ch_u = []; x = hu
        while True:
            ch_u.append(x % M)
            if x not in nxt: break
            x = nxt[x]
        ch_v = []; x = v
        while True:
            ch_v.append(x % M)
            if x not in nxt: break
            x = nxt[x]
        if set(ch_u) & set(ch_v): continue
        forbidden.add((u + M) % (2*M))
        forbidden.add((v + M) % (2*M))
        out_d[u] = 1; in_d[v] = 1; nxt[u] = v; prv[v] = u
        tot_l = len(ch_u) + len(ch_v)
        x = hu
        while True:
            head[x] = hu; tail[x] = tv; clen[x] = tot_l
            if x not in nxt: break
            x = nxt[x]

    # Extract disjoint chains!
    seen_base = set()
    chains = []
    # Sort chain heads by chain length descending!
    cand_heads = [u for u in range(2*M) if in_d[u] == 0 and u not in forbidden]
    cand_heads.sort(key=lambda u: -clen[u])
    for hu in cand_heads:
        seq = []; x = hu
        ok = True
        while True:
            if (x % M) in seen_base: ok = False; break
            seq.append(x)
            if x not in nxt: break
            x = nxt[x]
        if ok and len(seq) > 0:
            for x in seq: seen_base.add(x % M)
            chains.append([(rem_idxs[x % M], x >= M) for x in seq])
    return chains

# Invoice Row 0: pieces with solid navy [121,78,31] or yellow [10,214,255] block (>15% of piece area!)
inv_r0 = []
for idx in inv_reg:
    sub = raw[idx, :, 2:30]
    is_ny = (np.max(np.abs(sub - np.array([121.0,78.0,31.0])), axis=2) < 20) | (np.max(np.abs(sub - np.array([10.0,214.0,255.0])), axis=2) < 25)
    if is_ny.mean() > 0.15:
        # Upright: navy/yellow banner is at TOP of page (y < 160)!
        fl = (is_ny[160:].mean() > is_ny[:160].mean())
        inv_r0.append((idx, fl))

# Invoice Row 6: orient so horizontal navy bar is at y~116 (more white at bottom 40px than top 130px? Wait: in other_bot_montage row 1 col 6:
# top has "for" at y=15, navy bar at y=75, grey text at y=125, pure white from y=160..311! Let's check which half has pure white > 95%!)
inv_r6 = []
for idx in inv_bot:
    rw = (np.max(255.0 - raw[idx, :312, 2:30], axis=2) <= 5.0).mean(axis=1)
    # Bottom of page has >=100px pure white margin!
    fl = (rw[:100].mean() > rw[-100:].mean())
    inv_r6.append((idx, fl))

cr_ir0 = np.array([flip_p(clean[idx], 320) if fl else clean[idx] for idx, fl in inv_r0[:54]])
seq_ir0 = fast_open_tsp(lr_cost_mat(cr_ir0, 320))
inv_row0_ord = [inv_r0[k] for k in seq_ir0]

cr_ir6 = np.array([flip_p(clean[idx], 312) if fl else clean[idx] for idx, fl in inv_r6[:54]])
seq_ir6 = fast_open_tsp(lr_cost_mat(cr_ir6, 312))
inv_row6_ord = [inv_r6[k] for k in seq_ir6]

inv_chains = chain_into_rows(inv_reg, n_rows=6, fixed_r0=inv_r0[:54])
print(f"[{time.time()-t_start:.2f}s] Invoice R0:{len(inv_row0_ord)}, R6:{len(inv_row6_ord)}, top chain lengths:{[len(c) for c in inv_chains[:12]]}")

# Pack top Invoice chains into Rows 1..5 (checking uprightness of chains via text / light-blue header / packing 5 rows of <=54)
page1 = np.full((2232, 1728, 3), 255, dtype=np.uint8)
c0_off = max(0, (54 - len(inv_row0_ord)) // 2)
for c, (idx, fl) in enumerate(inv_row0_ord[:54]):
    cr = flip_p(clean[idx], 320) if fl else clean[idx]
    page1[0:320, (c0_off+c)*32:(c0_off+c+1)*32] = np.clip(np.round(cr), 0, 255).astype(np.uint8)
c6_off = max(0, (54 - len(inv_row6_ord)) // 2)
for c, (idx, fl) in enumerate(inv_row6_ord[:54]):
    cr = flip_p(clean[idx], 312) if fl else clean[idx]
    page1[6*320:6*320+312, (c6_off+c)*32:(c6_off+c+1)*32] = np.clip(np.round(cr[:312]), 0, 255).astype(np.uint8)

# Pack inv_chains greedily into 5 rows (r=1..5), up to 52 cols per row
row_bins = [[] for _ in range(5)]
for ch in inv_chains:
    placed = False
    for rb in row_bins:
        if len(rb) + len(ch) <= 53:
            rb.extend(ch); placed = True; break
    if not placed:
        # Put singletons in shortest bin
        for item in ch:
            shortest = min(row_bins, key=len)
            if len(shortest) < 54: shortest.append(item)

for r_i, rb in enumerate(row_bins, 1):
    off = max(0, (54 - len(rb)) // 2)
    for c, (idx, fl) in enumerate(rb[:54]):
        cr = flip_p(clean[idx], 320) if fl else clean[idx]
        page1[r_i*320:(r_i+1)*320, (off+c)*32:(off+c+1)*32] = np.clip(np.round(cr), 0, 255).astype(np.uint8)
cv2.imwrite("page1.png", page1)

# --- 4) SOLVE DOODLE (page4.png) ---
dood_r6 = []
for idx in dood_bot[:54]:
    rw = (np.max(255.0 - raw[idx, :312, 2:30], axis=2) <= 5.0).mean(axis=1)
    # Upright has white bottom margin at y=285..311!
    fl = (rw[:25].mean() > rw[-25:].mean())
    dood_r6.append((idx, fl))
cr_dr6 = np.array([flip_p(clean[idx], 312) if fl else clean[idx] for idx, fl in dood_r6])
seq_dr6 = fast_open_tsp(lr_cost_mat(cr_dr6, 312))
dood_row6_ord = [dood_r6[k] for k in seq_dr6]

dood_chains = chain_into_rows(dood_reg, n_rows=6, fixed_r0=None)
print(f"[{time.time()-t_start:.2f}s] Doodle R6:{len(dood_row6_ord)}, top chain lengths:{[len(c) for c in dood_chains[:15]]}")

page4 = np.full((2232, 1728, 3), 255, dtype=np.uint8)
d6_off = max(0, (54 - len(dood_row6_ord)) // 2)
for c, (idx, fl) in enumerate(dood_row6_ord[:54]):
    cr = flip_p(clean[idx], 312) if fl else clean[idx]
    page4[6*320:6*320+312, (d6_off+c)*32:(d6_off+c+1)*32] = np.clip(np.round(cr[:312]), 0, 255).astype(np.uint8)

d_bins = [[] for _ in range(6)]
for ch in dood_chains:
    placed = False
    for db in d_bins:
        if len(db) + len(ch) <= 53:
            db.extend(ch); placed = True; break
    if not placed:
        for item in ch:
            shortest = min(d_bins, key=len)
            if len(shortest) < 54: shortest.append(item)

for r_i, db in enumerate(d_bins):
    off = max(0, (54 - len(db)) // 2)
    for c, (idx, fl) in enumerate(db[:54]):
        cr = flip_p(clean[idx], 320) if fl else clean[idx]
        page4[r_i*320:(r_i+1)*320, (off+c)*32:(off+c+1)*32] = np.clip(np.round(cr), 0, 255).astype(np.uint8)
cv2.imwrite("page4.png", page4)
np.savez("inv_dood_chains.npz", inv_reg=inv_reg, inv_bot=inv_bot, dood_reg=dood_reg, dood_bot=dood_bot)
print(f"[{time.time()-t_start:.2f}s] Saved page1.png and page4.png!")
