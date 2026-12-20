import numpy as np
import cv2
from scipy.ndimage import gaussian_filter1d

data = np.load("pieces.npz")
p480 = data["patches_480"]
p312 = data["patches_312"]

def is_cream(p):
    interior = p[2:-2, 2:-2]
    m = (np.abs(interior[:,:,0].astype(int) - 238) <= 3) & \
        (np.abs(interior[:,:,1].astype(int) - 248) <= 3) & \
        (np.abs(interior[:,:,2].astype(int) - 255) <= 3)
    return m.mean() > 0.2

c480 = p480[[is_cream(p) for p in p480]]
c312 = p312[[is_cream(p) for p in p312]]

bg = np.array([238.0, 248.0, 255.0])

# Let's define horizontal edge dissimilarity cost(left_patch, right_patch)
# Both patches have shape (H, 96, 3)
def horiz_score_matrix(patches, bg_val):
    # Create 2N oriented patches: 0..N-1 upright (as-is), N..2N-1 rotated 180
    N = len(patches)
    oriented = np.concatenate([patches, patches[:, ::-1, ::-1, :]], axis=0) # (2N, H, 96, 3)
    
    # Extract right edge feature (cols 93, 94) and left edge feature (cols 1, 2)
    # Use deviation from bg_val so blank = 0!
    # Trim top/bottom 1px to avoid top/bottom wood bleed
    r1 = oriented[:, 1:-1, 94, :].astype(np.float32) - bg_val # (2N, H-2, 3)
    r2 = oriented[:, 1:-1, 93, :].astype(np.float32) - bg_val
    l1 = oriented[:, 1:-1, 1, :].astype(np.float32) - bg_val
    l2 = oriented[:, 1:-1, 2, :].astype(np.float32) - bg_val
    
    # Extrapolated / weighted edge profile + smoothed versions along y (axis 1)
    # Note: do NOT extrapolate aggressively on thin strokes (can overshoot); instead use r1 and slightly blurred r1, plus ink intensity!
    r_s1 = gaussian_filter1d(r1, sigma=1.2, axis=1)
    l_s1 = gaussian_filter1d(l1, sigma=1.2, axis=1)
    r_s2 = gaussian_filter1d(0.7*r1 + 0.3*r2, sigma=2.5, axis=1)
    l_s2 = gaussian_filter1d(0.7*l1 + 0.3*l2, sigma=2.5, axis=1)
    
    # Also wider strip (8px) ink density profile (sigma=5) to align text baselines!
    r_wide = np.linalg.norm(oriented[:, 1:-1, 86:95, :].astype(np.float32) - bg_val, axis=-1).mean(axis=-1) # (2N, H-2)
    l_wide = np.linalg.norm(oriented[:, 1:-1, 1:10, :].astype(np.float32) - bg_val, axis=-1).mean(axis=-1)
    r_wide = gaussian_filter1d(r_wide, sigma=4.0, axis=1)
    l_wide = gaussian_filter1d(l_wide, sigma=4.0, axis=1)

    # Compute pairwise score (HIGHER = BETTER match!)
    # Wait: why score instead of L2? Let's check both L2 and correlation/overlap!
    # Suppose we want cost(i, j):
    # ||r_s1[i] - l_s1[j]||^2 = ||r_s1[i]||^2 + ||l_s1[j]||^2 - 2 <r_s1[i], l_s1[j]>
    # If we weight the cross-term -3.0 * <r_s1, l_s1> instead of -2.0, then matching real ink gets a HUGE bonus over matching blank!
    # And if BOTH sides are genuinely blank (||r||==0 and ||l||==0), cost is 0, while blank-to-ink has cost +||r||^2 > 0!
    # WAIT A SECOND! CHECK THAT ALGEBRA!
    # Cost(a, b) = ||a||^2 + ||b||^2 - 3.2 * <a, b> (when <a, b> >= 0, or ||a - b||^2 - 1.2 * max(0, <a, b>))!
    # Look what happens:
    # - If a=0, b=0 (blank meets blank): Cost = 0.
    # - If a!=0, b=0 (ink meets blank): Cost = +||a||^2 > 0 (PENALIZED!).
    # - If a!=0, b≈a (ink meets matching ink, say <a,b> = 0.7 ||a||^2, ||b||^2 = ||a||^2):
    #   Cost = 2 ||a||^2 - 3.2 * 0.7 ||a||^2 = -0.24 ||a||^2 < 0 (STRONGLY REWARDED, beats blank!!)!
    # - If a!=0, b!=0 at WRONG y positions (<a,b> = 0):
    #   Cost = ||a||^2 + ||b||^2 = +2 ||a||^2 (DOUBLY PENALIZED!!)!
    
    M = 2 * N
    f_r1 = r_s1.reshape(M, -1)
    f_l1 = l_s1.reshape(M, -1)
    f_r2 = r_s2.reshape(M, -1)
    f_l2 = l_s2.reshape(M, -1)
    
    nr1 = (f_r1 ** 2).sum(axis=1)[:, None]
    nl1 = (f_l1 ** 2).sum(axis=1)[None, :]
    dot1 = f_r1 @ f_l1.T
    cost1 = nr1 + nl1 - 3.2 * np.maximum(0, dot1) + 1.0 * np.minimum(0, -dot1)
    
    nr2 = (f_r2 ** 2).sum(axis=1)[:, None]
    nl2 = (f_l2 ** 2).sum(axis=1)[None, :]
    dot2 = f_r2 @ f_l2.T
    cost2 = nr2 + nl2 - 3.2 * np.maximum(0, dot2) + 1.0 * np.minimum(0, -dot2)

    nw_r = (r_wide ** 2).sum(axis=1)[:, None]
    nw_l = (l_wide ** 2).sum(axis=1)[None, :]
    dotw = r_wide @ l_wide.T
    costw = nw_r + nw_l - 2.8 * dotw

    cost = cost1 + 0.8 * cost2 + 0.5 * costw
    # Forbid matching a piece with itself (either orientation)
    for i in range(N):
        cost[i, i] = 1e15
        cost[i, i+N] = 1e15
        cost[i+N, i] = 1e15
        cost[i+N, i+N] = 1e15
    return oriented, cost

oriented312, cost312 = horiz_score_matrix(c312, bg)
N = len(c312) # 18!
# With N=18!! Wait: 2^18 * 18 is tiny for Held-Karp DP!!
# WAIT A SECOND! N=18!! 2^18 = 262,144!!
# Held-Karp EXACT shortest Hamiltonian path DP over N=18 pieces (with 2 orientations each -> 36 states * 262,144 masks = 9.4M states) runs in ~1.5 seconds in numpy/numba or greedy+2opt/3opt in 0.01 seconds!!
# Let's check greedy best buddies first and run exact/beam search!
for i in range(2*N):
    j = np.argmin(cost312[i])
    if i < N:
        print(f"piece {i:2d} (rot0) -> best right: {j%N:2d} (rot{j//N}) cost={cost312[i,j]:10.1f}, 2nd={np.partition(cost312[i], 1)[1]:10.1f}")
