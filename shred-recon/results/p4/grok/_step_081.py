import numpy as np
from PIL import Image
import time, cv2
t0 = time.time()
p320 = np.load('pieces.npz')['p320']
N = len(p320)
L = p320[:, :, 1, :].astype(np.float32)
R = p320[:, :, -2, :].astype(np.float32)

A_edges = {0: R, 1: L[:, ::-1, :]}
B_edges = {0: L, 1: R[:, ::-1, :]}

# best right-partner for each (i, oa): (ssd, partner, partner_orient)
best = [[(1e18, -1, -1), (1e18, -1, -1)] for _ in range(N)]
second = np.full((N, 2), 1e18)

for oa in (0, 1):
    for ob in (0, 1):
        for sh in (0, -1, 1):
            Ae, Be = A_edges[oa], B_edges[ob]
            if sh > 0:
                Af = Ae[:, :-sh].reshape(N, -1)
                Bf = Be[:, sh:].reshape(N, -1)
            elif sh < 0:
                s = -sh
                Af = Ae[:, s:].reshape(N, -1)
                Bf = Be[:, :-s].reshape(N, -1)
            else:
                Af = Ae.reshape(N, -1)
                Bf = Be.reshape(N, -1)
            aa = (Af*Af).sum(1)[:, None]
            bb = (Bf*Bf).sum(1)[None, :]
            ssd = aa + bb - 2*(Af @ Bf.T)
            np.fill_diagonal(ssd, 1e18)
            mins = ssd.min(1)
            arg = ssd.argmin(1)
            for i in range(N):
                val = float(mins[i])
                if val < best[i][oa][0]:
                    # update second
                    if best[i][oa][0] < second[i, oa]:
                        second[i, oa] = best[i][oa][0]
                    best[i][oa] = (val, int(arg[i]), ob)
                elif val < second[i, oa]:
                    second[i, oa] = val

print('search', time.time()-t0, flush=True)

# mutual links
links = []
for i in range(N):
    for oa in (0, 1):
        ssd, b, ob = best[i][oa]
        if b < 0 or ssd > 40000:
            continue
        if second[i, oa] / (ssd + 1) < 1.4:
            continue
        # mutual: B's best match in the REVERSE direction.
        # Reverse: B with orient ob, its LEFT partner should be i.
        # We don't have left-seeking stored. Check: the link from B's perspective
        # as a right-seeker doesn't directly give left-seeking.
        # Instead verify: i is the best partner for b when b seeks left, i.e.
        # among all pieces' right edges, B's left edge best matches i's right.
        # Equivalent check: look at best[b] ... no that's b seeking right.
        # I'll do a direct check: compute SSD of this pair and see if any other
        # is better for B. Too slow per link. 
        # Alternative mutual definition: both (i,oa)->(b,ob) is i's best AND
        # there exists the reverse relationship stored if I also search left.
        # Quick mutual: b's best RIGHT partner is not the criterion.
        # Let me just accept non-mutual for now and resolve conflicts greedily by SSD.
        links.append((ssd, i, oa, b, ob))

links.sort()
print('links', len(links), 'best ssd', links[0][0] if links else None, 'median', links[len(links)//2][0] if links else None)

# Greedy chain: each piece has orient, left_link, right_link
orient = np.full(N, -1, np.int32)
right_of = np.full(N, -1, np.int32)  # right_of[i] = piece to the right of i
left_of = np.full(N, -1, np.int32)

used_links = 0
for ssd, i, oa, b, ob in links:
    if orient[i] != -1 and orient[i] != oa:
        continue
    if orient[b] != -1 and orient[b] != ob:
        continue
    if right_of[i] != -1 or left_of[b] != -1:
        continue
    # don't create cycles: walk left from i and right from b
    # simple cycle check: follow right from b, see if we reach i
    x = b
    cyc = False
    seen = 0
    while x != -1 and seen < N:
        if x == i:
            cyc = True
            break
        x = right_of[x]
        seen += 1
    if cyc:
        continue
    orient[i] = oa
    orient[b] = ob
    right_of[i] = b
    left_of[b] = i
    used_links += 1

print('used links', used_links, 'oriented', (orient>=0).sum())

# build chains
visited = np.zeros(N, bool)
chains = []
for i in range(N):
    if visited[i] or orient[i] < 0:
        continue
    if left_of[i] != -1:
        continue  # not a start
    chain = []
    x = i
    while x != -1 and not visited[x]:
        visited[x] = True
        chain.append(x)
        x = right_of[x]
    chains.append(chain)

chains.sort(key=len, reverse=True)
print('num chains', len(chains))
print('chain lengths', [len(c) for c in chains[:30]])
print('pieces in chains', sum(len(c) for c in chains))
print('t', time.time()-t0)

# save chain info
np.save('chains320.npy', np.array(chains, dtype=object))
np.save('orient320.npy', orient)
np.save('right_of320.npy', right_of)
print('saved')
