import os, warnings; warnings.filterwarnings("ignore")
import numpy as np, stable_retro as retro
from PIL import Image
H = os.path.dirname(os.path.abspath(__file__))
retro.data.Integrations.add_custom_path(os.path.join(H, "integration"))
env = retro.make("NinjaGaiden2CN-Nes", state=retro.State.NONE, inttype=retro.data.Integrations.ALL, use_restricted_actions=retro.Actions.ALL)
obs, info = env.reset()
print("buttons", env.buttons)
B = {b: i for i, b in enumerate(env.buttons)}
def press(names, n):
    a = np.zeros(len(env.buttons), dtype=np.int8)
    for x in names: a[B[x]] = 1
    for _ in range(n): obs, *_ , info = env.step(a)
    return obs, info
t = 0
for k in range(40):
    obs, info = press(["START"] if k % 4 == 0 else [], 30)
    if k % 4 == 3: Image.fromarray(obs).resize((512, 480)).save(os.path.join(H, "frames", f"probe_{k:02d}.png"))
print(info)
