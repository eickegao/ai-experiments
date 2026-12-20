import os
keep={'tray.png','answers.json',*[f'page{i}.png' for i in range(1,5)]}
scripts='build clean inv let_work djoin chain ph draf2 refine groups dr phmatch invwork classi let common dw text photo warp rerender inv2 lefinal ifinal extract draft analysisd invoice tryl'.split()
for f in os.listdir('.'):
 if f in keep or f.startswith('_'):continue
 if f.endswith(('.npy','.npz','.png')) or f in [s+'.py' for s in scripts]:os.remove(f)
print(sorted(f for f in os.listdir('.') if not f.startswith('_')))