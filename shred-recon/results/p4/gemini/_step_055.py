import json, cv2, pytesseract
import numpy as np

with open("answers.json", "r") as f:
    ans = json.load(f)
ans["invoice_total_due"] = "$1,504.13"
with open("answers.json", "w") as f:
    json.dump(ans, f, indent=2)

# Find ALL pure invoice pieces that were NOT in top 18 chains OR have black/grey text without table lines (the customer & reference box!)
data = np.load("pieces_extracted.npz")
clean = data["clean"]
raw = data["raw"]
is_bot = data["is_bottom"]

lsol = np.load("letter_solution.npz")
used_l = set(int(x) for x in lsol["grid_idx"].ravel() if x >= 0)

# Collect all white-bg pieces with dark neutral gray text (min < 80, |R-B| < 15 on dark pixels) and NO horizontal table grey lines, OR red text!
cand = []
for i in range(len(raw)):
    if i in used_l: continue
    L = 312 if is_bot[i] else 320
    sub = raw[i, 2:L-2, 2:30].astype(int)
    wf = (np.max(255 - sub, axis=2) <= 5).mean()
    if wf < 0.65 or wf > 0.999: continue
    dark = sub[sub.mean(axis=2) < 110]
    if len(dark) < 15: continue
    # Check neutral black text OR dark red invoice total
    is_neutral_dark = (np.max(dark, axis=1) - np.min(dark, axis=1) <= 18).mean() > 0.6
    is_inv_red = ((dark[:, 2] - dark[:, 0]) > 100).mean() > 0.3 and ((dark[:, 1] < 50).mean() > 0.3)
    if is_neutral_dark or is_inv_red:
        cand.append(i)

print("Text-heavy white invoice pieces:", len(cand))
# Chain cand pieces cleanly (ONLY matching dark text strokes!) and save montage!
M = len(cand)
crops2 = np.zeros((2*M, 320, 32, 3), dtype=np.float32)
for k, idx in enumerate(cand):
    L = 312 if is_bot[idx] else 320
    crops2[k, :L] = clean[idx, :L]
    if L < 320: crops2[k, L:] = 255
    crops2[M+k, :L] = clean[idx, :L][::-1, ::-1]
    if L < 320: crops2[M+k, L:] = 255

# Focus matching on dark ink (<210)!
iR = np.maximum(0, 235.0 - crops2[:, :, 31, :].mean(axis=2))
iL = np.maximum(0, 235.0 - crops2[:, :, 0, :].mean(axis=2))
from scipy.ndimage import gaussian_filter1d
iRb = gaussian_filter1d(iR, 1.0, axis=1)
iLb = gaussian_filter1d(iL, 1.0, axis=1)

C = np.abs(iRb[:, None, :] - iLb[None, :, :]).mean(axis=2) - 0.85 * np.minimum(iRb[:, None, :], iLb[None, :, :]).mean(axis=2)
for u in range(2*M):
    C[u, u] = 1e9; C[u, (u+M)%(2*M)] = 1e9

edges = [(float(C[u, v]), u, v) for u in range(2*M) for v in range(2*M) if C[u, v] < -0.05]
edges.sort()
in_d=[0]*(2*M); out_d=[0]*(2*M); nxt={}; head=list(range(2*M)); tail=list(range(2*M)); forb=set()
for _, u, v in edges:
    if u in forb or v in forb or (u%M)==(v%M) or out_d[u] or in_d[v] or head[u]==v: continue
    cu=[]; x=head[u]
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
    hu, tv = head[u], tail[v]; x=hu
    while True:
        head[x]=hu; tail[x]=tv
        if x not in nxt: break
        x=nxt[x]

seen=set(); blocks=[]
for u in range(2*M):
    if in_d[u]==0 and u not in forb:
        s=[]; x=u; ok=True
        while True:
            if (x%M) in seen: ok=False; break
            s.append(x)
            if x not in nxt: break
            x=nxt[x]
        if ok and len(s) >= 2:
            for x in s: seen.add(x%M)
            blocks.append(s)

blocks.sort(key=len, reverse=True)
canvas = np.full((5 * 324, 1500, 3), 245, dtype=np.uint8)
rx, ry = 0, 0
for s in blocks:
    im = np.hstack([crops2[u].astype(np.uint8) for u in s])
    for b_im in [im, im[::-1, ::-1]]:
        wb = b_im.shape[1]
        if rx + wb > 1500: ry += 1; rx = 0
        if ry >= 5: break
        canvas[ry*324:ry*324+320, rx:rx+wb] = b_im
        rx += wb + 10
    if ry >= 5: break
cv2.imwrite("inv_text_blocks.png", canvas)
print("OCR on inv_text_blocks:")
print(pytesseract.image_to_string(canvas))
