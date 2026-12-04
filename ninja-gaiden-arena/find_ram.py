"""Search RAM for the player's position/scroll while holding RIGHT from Stage1.state."""
import os, gzip, warnings; warnings.filterwarnings("ignore")
import numpy as np, stable_retro as retro
from PIL import Image
H = os.path.dirname(os.path.abspath(__file__))
retro.data.Integrations.add_custom_path(os.path.join(H, "integration"))
env = retro.make("NinjaGaiden2CN-Nes", state=os.path.join(H, "integration/NinjaGaiden2CN-Nes/Stage1.state"), inttype=retro.data.Integrations.ALL, use_restricted_actions=retro.Actions.ALL)
env.reset(); B = {b: i for i, b in enumerate(env.buttons)}
def act(names=()):
    a = np.zeros(len(env.buttons), dtype=np.int8)
    for x in names: a[B[x]] = 1
    return a
rams, shots = [], []
for i in range(600):
    obs, *_ = env.step(act(["RIGHT"] + (["A"] if (i // 20) % 3 == 0 else [])))
    if i % 10 == 0: rams.append(env.get_ram().copy())
    if i % 100 == 99: shots.append(obs)
R = np.array(rams).astype(int)
for a in range(R.shape[1]):
    d = np.diff(R[:, a]); ch = np.count_nonzero(d)
    if ch >= 8 and (np.all(d >= -1) or np.all((d >= 0) | (d < -200))):
        print(hex(a), list(R[::6, a]))
im = Image.new("RGB", (256 * 3, 240 * 2))
for i, s in enumerate(shots): im.paste(Image.fromarray(s), (256 * (i % 3), 240 * (i // 3)))
im.save(os.path.join(H, "frames", "right_sheet.png")); print(env.data.lookup_all())
for a in list(range(0xb8, 0xd0)) + [0x40, 0x41, 0x86, 0x87, 0x88, 0x89, 0x8a, 0x8b]:
    print(hex(a), list(R[::3, a]))
