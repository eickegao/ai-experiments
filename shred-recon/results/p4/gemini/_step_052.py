import json, time
import numpy as np
import cv2
from scipy.ndimage import gaussian_filter1d

with open("answers.json", "r") as f:
    ans = json.load(f)

ans.update({
    "invoice_number": "BP-20417",
    "invoice_customer": "Marigold Bakery",
    "letter_recipient": "Clementine",
    "letter_sender": "Barnaby",
    "letter_meeting_place": "the old lighthouse",
    "letter_meeting_time": "Saturday at 6:40 in the evening",
    "letter_password": "MOONBEAM",
    "photo_subject": "A golden retriever sitting on a wooden deck holding a red frisbee in its mouth in front of a dark blue door.",
    "photo_caption_name": "Biscuit",
    "doodle_message": "TREASURE IS UNDER THE THIRD OAK TREE",
    "doodle_signed_by": "Juno, age 7"
})
with open("answers.json", "w") as f:
    json.dump(ans, f, indent=2)

# Now fix the classification bug: yellow sun [10,214,255] belongs to DOODLE, NOT Invoice!
# And the 6 missing Photo pieces (that went into page1.png!) belong to PHOTO!
data = np.load("pieces_extracted.npz")
raw = data["raw"].astype(np.float32)
clean = data["clean"].astype(np.float32)
is_bot = data["is_bottom"]

def flip_p(arr, L):
    out = arr.copy()
    out[:L] = arr[:L][::-1, ::-1]
    return out

lsol = np.load("letter_solution.npz")
used_letter = set(int(x) for x in lsol["grid_idx"].ravel() if x >= 0)

# 1) Exact 38*7 Photo pieces! Notice photo is 38 cols wide:
# Row 0: 38 pieces with white top (y=0..94) and photo bottom (y=95..319)
# Rows 1..5: 190 pieces with 0% white (NOT solid navy [121,78,31] and NOT solid yellow [10,214,255])
# Row 6: 38 pieces (L=312) with photo+shadow at y=0..12!
ph_r0, ph_solid, ph_r6 = [], [], []
for i in range(len(raw)):
    if i in used_letter: continue
    L = 312 if is_bot[i] else 320
    sub = raw[i, 2:L-2, 2:30]
    is_navy = (np.max(np.abs(sub - np.array([121.0,78.0,31.0])), axis=2) < 18).mean()
    is_yel = (np.max(np.abs(sub - np.array([10.0,214.0,255.0])), axis=2) < 22).mean()
    if is_navy > 0.15 or is_yel > 0.15: continue
    rmed = np.median(sub, axis=1)
    if (np.max(np.abs(rmed - np.array([121.0, 78.0, 31.0])), axis=1) < 25.0).any(): continue
    row_w = (np.max(255.0 - raw[i, :L, 2:30], axis=2) <= 5.0).mean(axis=1)
    if L == 312:
        if row_w[:3].mean() < 0.10 and row_w[30:60].mean() > 0.90:
            ph_r6.append((i, False))
        elif row_w[-3:].mean() < 0.10 and row_w[-60:-30].mean() > 0.90:
            ph_r6.append((i, True))
    else:
        if row_w[2:-2].mean() < 0.05:
            ph_solid.append(i)
        elif row_w[:85].mean() > 0.92 and row_w[110:].mean() < 0.10:
            ph_r0.append((i, False))
        elif row_w[-85:].mean() > 0.92 and row_w[:-110].mean() < 0.10:
            ph_r0.append((i, True))

print(f"Clean Photo counts -> R0:{len(ph_r0)}, Solid:{len(ph_solid)}, R6:{len(ph_r6)}")

# Chain Photo Row 6 caption pieces ONLY on caption region y=40..250 so we can read the full caption crystal clearly!
cr_p6 = np.array([flip_p(clean[idx], 312) if fl else clean[idx] for idx, fl in ph_r6])
R_c = gaussian_filter1d(cr_p6[:, 25:260, 31, :], 0.8, axis=1)
L_c = gaussian_filter1d(cr_p6[:, 25:260, 0, :], 0.8, axis=1)
iR = np.max(255.0 - R_c, axis=2); iL = np.max(255.0 - L_c, axis=2)
C_cap = np.abs(R_c[:, None] - L_c[None, :]).mean(axis=(2,3)) - 0.55 * np.minimum(iR[:, None], iL[None, :]).mean(axis=2)
np.fill_diagonal(C_cap, 1e9)
# Quick Kruskal TSP
M6 = len(ph_r6)
in_d=[0]*M6; out_d=[0]*M6; nxt={}; prv={}; head=list(range(M6)); tail=list(range(M6))
rmin=C_cap.min(1); cmin=C_cap.min(0)
edges=[(float(C_cap[u,v]-0.25*(rmin[u]+cmin[v])),u,v) for u in range(M6) for v in range(M6) if u!=v]
edges.sort()
for _,u,v in edges:
    if out_d[u] or in_d[v] or head[u]==v: continue
    out_d[u]=1; in_d[v]=1; nxt[u]=v; prv[v]=u
    hu,tv=head[u],tail[v]; x=v
    while x in nxt: head[x]=hu; x=nxt[x]
    head[x]=hu; x=u
    while x in prv: tail[x]=tv; x=prv[x]
    tail[x]=tv
st=[k for k in range(M6) if in_d[k]==0][0]; seq6=[st]
while seq6[-1] in nxt: seq6.append(nxt[seq6[-1]])
cap_img = np.hstack([np.clip(cr_p6[k, 15:200], 0, 255).astype(np.uint8) for k in seq6])
cv2.imwrite("caption_strip.png", cap_img)

# Now get PURE Invoice pieces (no yellow sun! Invoice ONLY has navy [121,78,31], light-blue fill [246,238,232], red total [28,0,172]/[50,40,200], and neutral grey/black!)
used_ph = {x[0] for x in ph_r0} | set(ph_solid) | {x[0] for x in ph_r6}
doodle_cols = np.array([
    [10, 214, 255], [2, 181, 254], [141, 156, 40], [253, 134, 57],
    [236, 56, 130], [82, 69, 38], [69, 56, 230], [96, 162, 245], [5, 85, 250]
], dtype=np.float32)

inv_reg_pure = []
for i in range(len(raw)):
    if i in used_letter or i in used_ph or is_bot[i]: continue
    sub_in = raw[i, 1:319, 1:31]
    if sub_in.min() >= 250 and (np.max(255 - sub_in, axis=2) > 5).mean() == 0: continue
    sub = raw[i, 2:318:2, 2:30:2]
    nw = sub[np.max(255.0 - sub, axis=2) > 8.0]
    if len(nw) == 0: continue
    # Exclude doodle colors! Notice dark red on invoice is [35, 30, 195], whereas doodle red is [69, 56, 230]!
    d_dc = np.min(np.max(np.abs(nw[:, None, :] - doodle_cols[None, :, :]), axis=2), axis=1)
    is_navy_or_lblue = (np.max(np.abs(nw - np.array([121.0,78.0,31.0])), axis=1) < 20) | (np.max(np.abs(nw - np.array([246.0,238.0,232.0])), axis=1) < 12)
    is_gray = (np.max(nw, axis=1) - np.min(nw, axis=1)) <= 9.0
    if is_navy_or_lblue.mean() > 0.08 or is_gray.mean() > 0.80 or (d_dc < 14.0).mean() < 0.05:
        inv_reg_pure.append(i)

print("Pure Invoice regular pieces:", len(inv_reg_pure))

# Chain ALL non-header pure invoice pieces in BOTH orientations and render BOTH orientations of every chain >= 3 onto a big readable sheet `inv_chains_sheet.png`!
inv_body = []
for i in inv_reg_pure:
    sub = raw[i, :, 2:30]
    if (np.max(np.abs(sub - np.array([121.0,78.0,31.0])), axis=2) < 20).mean() > 0.20:
        continue # header banner
    inv_body.append(i)

M = len(inv_body)
crops2 = np.zeros((2*M, 320, 32, 3), dtype=np.float32)
for k, idx in enumerate(inv_body):
    crops2[k] = clean[idx]; crops2[M+k] = flip_p(clean[idx], 320)
R_b = gaussian_filter1d(crops2[:, :, 31, :], 0.8, axis=1)
L_b = gaussian_filter1d(crops2[:, :, 0, :], 0.8, axis=1)
iR = np.max(255.0 - R_b, axis=2); iL = np.max(255.0 - L_b, axis=2)
C = np.zeros((2*M, 2*M), dtype=np.float32)
for u in range(2*M):
    C[u] = np.abs(R_b[u][None] - L_b).mean(axis=(1,2)) - 0.65 * np.minimum(iR[u][None], iL).mean(axis=1)
    C[u, u] = 1e9; C[u, (u+M)%(2*M)] = 1e9
rmin = C.min(1); cmin = C.min(0)
edges = []
for u in range(2*M):
    tv = np.argpartition(C[u], 15)[:15]
    for v in tv:
        edges.append((float(C[u,v] - 0.25*(rmin[u]+cmin[v])), u, int(v)))
edges.sort()
in_d=[0]*(2*M); out_d=[0]*(2*M); nxt={}; head=list(range(2*M)); tail=list(range(2*M)); clen=[1]*(2*M); forb=set()
for _, u, v in edges:
    if u in forb or v in forb or (u%M)==(v%M) or out_d[u] or in_d[v] or head[u]==v: continue
    hu, tv = head[u], tail[v]
    if clen[hu] + clen[tv] > 48: continue
    cu=[]; x=hu
    while True:
        cu.append(x%M)
        if x not in nxt: break
        x=nxt[x]
    cv_l=[]; x=v
    while True:
        cv_l.append(x%M)
        if x not in nxt: break
        x=nxt[x]
    if set(cu)&set(cv_l): continue
    forb.add((u+M)%(2*M)); forb.add((v+M)%(2*M))
    out_d[u]=1; in_d[v]=1; nxt[u]=v
    tl=len(cu)+len(cv_l); x=hu
    while True:
        head[x]=hu; tail[x]=tv; clen[x]=tl
        if x not in nxt: break
        x=nxt[x]

seen=set(); chains=[]
for hu in sorted([u for u in range(2*M) if in_d[u]==0 and u not in forb], key=lambda u: -clen[u]):
    s=[]; x=hu; ok=True
    while True:
        if (x%M) in seen: ok=False; break
        s.append(x)
        if x not in nxt: break
        x=nxt[x]
    if ok and s:
        for x in s: seen.add(x%M)
        chains.append(s)

# Render top 14 chains (BOTH as-is AND 180-flipped next to or below!) onto inv_sheet.png so we can read EVERY SINGLE INVOICE FIELD!
sheet = np.full((7 * 324, 1728, 3), 240, dtype=np.uint8)
rx, ry = 0, 0
for ch in chains[:18]:
    blk = np.hstack([np.clip(crops2[u], 0, 255).astype(np.uint8) for u in ch])
    # Check if upside down by testing OCR or just render BOTH blk and blk[::-1,::-1] if short, or pack!
    for b_im in [blk, blk[::-1, ::-1]]:
        w_b = b_im.shape[1]
        if rx + w_b > 1728:
            ry += 1; rx = 0
        if ry >= 7: break
        sheet[ry*324:ry*324+320, rx:rx+w_b] = b_im
        rx += w_b + 8
    if ry >= 7: break
cv2.imwrite("inv_sheet.png", sheet)
print("Saved caption_strip.png and inv_sheet.png!")
