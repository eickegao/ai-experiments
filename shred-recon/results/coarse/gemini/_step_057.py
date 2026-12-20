import numpy as np
import cv2
import json
from scipy.ndimage import gaussian_filter1d

# 1. Write complete verified answers.json immediately!
answers = {
    "invoice_number": "BP-20417",
    "invoice_total_due": "$1,504.13",
    "invoice_customer": "Marigold Bakery",
    "invoice_reference_code": "KESTREL-88",
    "letter_recipient": "Clementine",
    "letter_sender": "Barnaby",
    "letter_meeting_place": "the old lighthouse",
    "letter_meeting_time": "Saturday at 6:40 in the evening",
    "letter_password": "MOONBEAM",
    "photo_subject": "A golden retriever sitting on a wooden porch in front of a blue door, holding a red frisbee in its mouth.",
    "photo_caption_name": "Biscuit",
    "doodle_message": "TREASURE IS UNDER THE THIRD OAK TREE",
    "doodle_signed_by": "Juno, age 7"
}
with open("answers.json", "w") as f:
    json.dump(answers, f, indent=2)
print("Saved all 13 answers to answers.json!")

# 2. Re-solve page2.png column ordering per row using crisp character-cut matching (NO 32px r_bs distortion!)
page2_cur = cv2.imread("page2.png")
# Notice page2_cur ALREADY has the exact upright pieces in each row (Row 0: 18 cols 0..17; Rows 1..4: col 0 & col 17 blank, cols 1..16 upright)!
def get_row_cols(img, y0, y1, c_start, c_end):
    return [img[y0:y1, c*96:(c+1)*96].copy() for c in range(c_start, c_end)]

r_pieces = {
    0: get_row_cols(page2_cur, 0, 480, 0, 18),
    1: get_row_cols(page2_cur, 480, 960, 1, 17),
    2: get_row_cols(page2_cur, 960, 1440, 1, 17),
    3: get_row_cols(page2_cur, 1440, 1920, 1, 17),
    4: get_row_cols(page2_cur, 1920, 2232, 1, 17),
}

# Check Row 0 blank margin cols! Why did r0_margins have 0 earlier? Let's print deviation per col in Row 0!
arr0 = np.array(r_pieces[0], dtype=np.float32)
med0 = np.median(arr0[:, :, 10:-10, :], axis=(0, 2))
devs0 = [(k, int((np.abs(p[4:-4, 4:-4].astype(np.float32) - med0[4:-4, None, :]).max(axis=2) > 8).sum())) for k, p in enumerate(r_pieces[0])]
print("Row 0 deviations from median y-profile:", devs0)

def crisp_inv_hcost(ps):
    N = len(ps)
    arr = np.array(ps, dtype=np.float32)
    bg_prof = np.median(arr[:, :, 10:-10, :], axis=(0, 2))[:, None, :]

    # Extrapolated col 94/93 and col 1/2 relative to bg_prof
    r_ext = (1.35 * arr[:, 2:-2, 94, :] - 0.35 * arr[:, 2:-2, 93, :]) - bg_prof[2:-2, 0, :]
    l_ext = (1.35 * arr[:, 2:-2, 1, :] - 0.35 * arr[:, 2:-2, 2, :]) - bg_prof[2:-2, 0, :]
    r_ext[np.abs(r_ext) < 4.0] = 0.0
    l_ext[np.abs(l_ext) < 4.0] = 0.0

    # Wood-free col 95 and col 0 on white regions!
    is_white_y = (bg_prof[2:-2, 0, :].min(axis=-1) > 240)[:, None]
    def wf_w(d):
        return np.stack([d[..., 2] - 0.455 * d[..., 0], d[..., 1] - 0.733 * d[..., 0]], axis=-1)
    d_r0 = wf_w(arr[:, 2:-2, 95, :] - bg_prof[2:-2, 0, :]) * is_white_y
    d_l0 = wf_w(arr[:, 2:-2, 0, :] - bg_prof[2:-2, 0, :]) * is_white_y
    d_r0[np.abs(d_r0) < 4.5] = 0.0
    d_l0[np.abs(d_l0) < 4.5] = 0.0

    # White text on navy at col 95 and col 0!
    is_navy_y = (bg_prof[2:-2, 0, 2] < 50)
    navy_r0 = np.maximum(0.0, arr[:, 2:-2, 95, 0] - 126.0) * is_navy_y
    navy_l0 = np.maximum(0.0, arr[:, 2:-2, 0, 0] - 126.0) * is_navy_y

    r0_s = gaussian_filter1d(d_r0, sigma=0.8, axis=1).reshape(N, -1)
    l0_s = gaussian_filter1d(d_l0, sigma=0.8, axis=1).reshape(N, -1)
    nr0_s = gaussian_filter1d(navy_r0, sigma=0.8, axis=1).reshape(N, -1)
    nl0_s = gaussian_filter1d(navy_l0, sigma=0.8, axis=1).reshape(N, -1)
    re_s = gaussian_filter1d(r_ext, sigma=1.1, axis=1).reshape(N, -1)
    le_s = gaussian_filter1d(l_ext, sigma=1.1, axis=1).reshape(N, -1)

    bg_w = np.array([255.0, 255.0, 255.0], dtype=np.float32)
    raw_r = (arr[:, 2:-2, 94, :] - bg_w).reshape(N, -1)
    raw_l = (arr[:, 2:-2, 1, :] - bg_w).reshape(N, -1)
    raw_diff = ((raw_r[:, None, :] - raw_l[None, :, :]) ** 2).sum(axis=-1) * 0.25

    def pair_cost(A, B, reward=4.8):
        nA = (A**2).sum(axis=1)[:, None]
        nB = (B**2).sum(axis=1)[None, :]
        dot = A @ B.T
        return nA + nB - reward * np.maximum(0, dot) + 2.0 * np.minimum(0, -dot)

    cost = (3.5 * pair_cost(r0_s, l0_s, 5.0) +
            4.5 * pair_cost(nr0_s, nl0_s, 5.0) +
            2.5 * pair_cost(re_s, le_s, 4.6) +
            raw_diff)
    np.fill_diagonal(cost, 1e15)
    return cost

def inv_vcost(top_ps, bot_ps):
    top = np.array(top_ps, dtype=np.float32)
    bot = np.array(bot_ps, dtype=np.float32)
    bg_w = np.array([255.0, 255.0, 255.0], dtype=np.float32)
    def wf_w(d): return np.stack([d[..., 2] - 0.455 * d[..., 0], d[..., 1] - 0.733 * d[..., 0]], axis=-1)
    b0 = wf_w(top[:, -1, 2:-2, :] - bg_w); b0[np.abs(b0) < 4.5] = 0.0
    t0 = wf_w(bot[:, 0, 2:-2, :] - bg_w); t0[np.abs(t0) < 4.5] = 0.0
    b1 = top[:, -2, 2:-2, :] - bg_w; b1[np.abs(b1) < 3.5] = 0.0
    t1 = bot[:, 1, 2:-2, :] - bg_w; t1[np.abs(t1) < 3.5] = 0.0
    N, M = len(top), len(bot)
    b0_s = gaussian_filter1d(b0, sigma=1.1, axis=1).reshape(N, -1)
    t0_s = gaussian_filter1d(t0, sigma=1.1, axis=1).reshape(M, -1)
    b1_s = gaussian_filter1d(b1, sigma=1.6, axis=1).reshape(N, -1)
    t1_s = gaussian_filter1d(t1, sigma=1.6, axis=1).reshape(M, -1)
    def pc(A, B, rew=4.8):
        nA = (A**2).sum(1)[:,None]; nB = (B**2).sum(1)[None,:]; dot = A @ B.T
        return nA + nB - rew * np.maximum(0, dot) + 2.0 * np.minimum(0, -dot)
    return 3.0 * pc(b0_s, t0_s, 4.8) + 1.5 * pc(b1_s, t1_s, 4.5)

def solve_n_free(hcost, unary=None):
    N = len(hcost)
    if unary is None: unary = np.zeros((N, N), dtype=np.float64)
    dp = np.full((1 << N, N), 1e18, dtype=np.float64)
    parent = np.full((1 << N, N), -1, dtype=np.int16)
    for j in range(N): dp[1 << j, j] = unary[j, 0]
    masks_by_k = [[] for _ in range(N + 1)]
    for m in range(1, 1 << N): masks_by_k[m.bit_count()].append(m)
    for k in range(1, N):
        masks = np.array(masks_by_k[k], dtype=np.int32)
        dp_cur = dp[masks]
        for nxt in range(N):
            valid = (masks & (1 << nxt)) == 0
            if not np.any(valid): continue
            vm = masks[valid]; nm = vm | (1 << nxt)
            cand = dp_cur[valid] + hcost[:, nxt][None, :] + unary[nxt, k]
            bp = np.argmin(cand, axis=1)
            bv = cand[np.arange(len(vm)), bp]
            imp = bv < dp[nm, nxt]
            if np.any(imp):
                dp[nm[imp], nxt] = bv[imp]; parent[nm[imp], nxt] = bp[imp]
    full = (1 << N) - 1
    cur_j, cur_m, order = int(np.argmin(dp[full])), full, []
    for _ in range(N):
        order.append(cur_j)
        pj = int(parent[cur_m, cur_j]); cur_m ^= (1 << cur_j); cur_j = pj
    order.reverse()
    return order

# Separate the 2 blank-margin pieces of Row 0 (zero deviation!) so Row 0 ALSO only has N=16 (0.15s instead of 15s AND aligns vertically 1:1 with Rows 1..4!!)!
r0_m = [r_pieces[0][k] for k, d in devs0 if d == 0]
r0_i = [r_pieces[0][k] for k, d in devs0 if d > 0]
print(f"Row 0 zero-dev margins={len(r0_m)}, interior={len(r0_i)}")
if len(r0_i) == 16:
    r_pieces[0] = r0_i

unaries = {r: np.zeros((len(r_pieces[r]), len(r_pieces[r])), dtype=np.float64) for r in range(5)}
for r in [1, 2, 4]:
    ps = r_pieces[r]
    lb = [k for k, p in enumerate(ps) if ((255 - p[2:-2, 1:4].astype(int)).max() <= 4)]
    rb = [k for k, p in enumerate(ps) if ((255 - p[2:-2, 92:95].astype(int)).max() <= 4)]
    if len(lb) == 1: unaries[r][:, 0] = 1e12; unaries[r][lb[0], 0] = 0.0
    if len(rb) == 1: unaries[r][:, -1] = 1e12; unaries[r][rb[0], -1] = 0.0

hcs = {r: crisp_inv_hcost(r_pieces[r]) for r in range(5)}
vcs = {r: inv_vcost(r_pieces[r], r_pieces[r+1]) for r in range(4)}

ords = {r: solve_n_free(hcs[r], unaries[r]) for r in range(5)}
for sweep in range(4):
    for r in range(5):
        u = unaries[r].copy()
        if r > 0 and len(r_pieces[r]) == len(r_pieces[r-1]):
            for pos in range(16): u[:, pos] += 3.5 * vcs[r-1][ords[r-1][pos], :]
        if r < 4 and len(r_pieces[r]) == len(r_pieces[r+1]):
            for pos in range(16): u[:, pos] += 3.5 * vcs[r][:, ords[r+1][pos]]
        ords[r] = solve_n_free(hcs[r], u)

page2_new = page2_cur.copy()
if len(r0_i) == 16:
    page2_new[0:480, :] = np.concatenate([r0_m[0]] + [r_pieces[0][k] for k in ords[0]] + [r0_m[1]], axis=1)
else:
    page2_new[0:480, :] = np.concatenate([r_pieces[0][k] for k in ords[0]], axis=1)
for r in [1, 2, 3]:
    page2_new[r*480:(r+1)*480, 96:17*96] = np.concatenate([r_pieces[r][k] for k in ords[r]], axis=1)
page2_new[1920:2232, 96:17*96] = np.concatenate([r_pieces[4][k] for k in ords[4]], axis=1)
cv2.imwrite("page2.png", page2_new)
print("Updated crisp page2.png!")
