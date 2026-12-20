import os,json
from PIL import Image
for n in range(1,5):
 p=f'page{n}.png';t=f'better{n}.png';im=Image.open(t);assert im.size==(1728,2232) and im.mode=='RGB';im.verify();os.replace(t,p);print(p,os.stat(p).st_size)
z=json.load(open('answers.json'));assert len(z)==13 and all(type(v)==str and len(v)>0 for v in z.values());print(json.dumps(z,indent=2))
for f in '''a.jpg b.jpg bad.jpg chk.png dg.png do.png doodle.py ds.png ex2.py extract.py final1.png final2.png final3.png final4.png fit.py fixed grid.jpg i.png inv1.png inv10.png inv14.png inv271.png inv357.png inv5.png inv61.png invert.py iv.jpg l.png let.jpg letter.py lg.png lg2.png log ls.jpg make.py mask.png meta new p.jpg p1.py p2.py p3.py p4.py photo.py ps rec reconstruct.py refine.py rem.jpg render.py rs s.jpg s2.png sets.py short.png small.jpg ss.png test.png util.py v.png quality.py clean.py diff1.jpg diff2.jpg diff3.jpg diff4.jpg'''.split():
 if os.path.isfile(f): os.remove(f)