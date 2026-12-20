import numpy as np

data = np.load("pieces.npz")
p480 = data["patches_480"]
p312 = data["patches_312"]

def is_cream(p):
    interior = p[2:-2, 2:-2]
    m = (np.abs(interior[:,:,0].astype(int) - 238) <= 3) & \
        (np.abs(interior[:,:,1].astype(int) - 248) <= 3) & \
        (np.abs(interior[:,:,2].astype(int) - 255) <= 3)
    return m.mean() > 0.2

cream480 = np.array([is_cream(p) for p in p480])
cream312 = np.array([is_cream(p) for p in p312])

def check_blank(patches, bg_color):
    n_blank = 0
    stats = []
    for p in patches:
        interior = p[1:-1, 1:-1].astype(int)
        diff = np.abs(interior - bg_color).max(axis=2)
        non_bg = (diff > 5).sum()
        if non_bg == 0:
            n_blank += 1
        l = (np.abs(p[1:-1, 1:3].astype(int) - bg_color).max(axis=2) > 5).sum()
        r = (np.abs(p[1:-1, -3:-1].astype(int) - bg_color).max(axis=2) > 5).sum()
        t = (np.abs(p[1:3, 1:-1].astype(int) - bg_color).max(axis=2) > 5).sum()
        b = (np.abs(p[-3:-1, 1:-1].astype(int) - bg_color).max(axis=2) > 5).sum()
        stats.append((non_bg, l, r, t, b))
    return n_blank, np.array(stats)

nb_c480, st_c480 = check_blank(p480[cream480], np.array([238, 248, 255]))
nb_c312, st_c312 = check_blank(p312[cream312], np.array([238, 248, 255]))
print(f"Cream 480 blank: {nb_c480}/72, Cream 312 blank: {nb_c312}/18")
print("Cream 480 zero left-or-right edges:", ((st_c480[:,1]==0) & (st_c480[:,2]==0)).sum())

nb_w480, st_w480 = check_blank(p480[~cream480], np.array([255, 255, 255]))
nb_w312, st_w312 = check_blank(p312[~cream312], np.array([255, 255, 255]))
print(f"White 480 blank: {nb_w480}/216, White 312 blank: {nb_w312}/54")
