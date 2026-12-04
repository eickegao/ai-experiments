"""Boot the ROM to the start of Stage 1-1 and save a state (Stage1.state)."""
import os, gzip, warnings; warnings.filterwarnings("ignore")
import numpy as np, stable_retro as retro
from PIL import Image
H = os.path.dirname(os.path.abspath(__file__))
retro.data.Integrations.add_custom_path(os.path.join(H, "integration"))
env = retro.make("NinjaGaiden2CN-Nes", state=retro.State.NONE, inttype=retro.data.Integrations.ALL, use_restricted_actions=retro.Actions.ALL)
env.reset(); B = {b: i for i, b in enumerate(env.buttons)}
def act(names=()):
    a = np.zeros(len(env.buttons), dtype=np.int8)
    for x in names: a[B[x]] = 1
    return a
seq = [(30, ["START"]), (90, []), (30, ["START"]), (90, []), (30, [])]
for n, b in seq:
    for _ in range(n): obs, *_ = env.step(act(b))
Image.fromarray(obs).save(os.path.join(H, "frames", "boot_check.png"))
open(os.path.join(H, "integration/NinjaGaiden2CN-Nes/Stage1.state"), "wb").write(gzip.compress(env.em.get_state()))
print(env.data.lookup_all())
