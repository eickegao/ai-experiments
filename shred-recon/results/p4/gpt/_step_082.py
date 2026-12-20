open('classi.py','w').write('''from common import *
x=np.setdiff1d(other,np.load('phids.npy'));header=[];doo=[];inv=[];shade=[];blank=[];gray=[]
for i in map(int,x):
 p=get(i).astype('int16');b,g,r=p.transpose(2,0,1);blue=(b-r>30)&(b-g>10)&(g-r>15)&(b-r<120);light=(b>238)&(r<236)&(b-r>9);strong=(np.ptp(p,axis=2)>25)&(~blue)
 if np.sum(blue)>5000:header.append(i)
 elif np.sum(blue)>100 and np.sum(strong)<30:inv.append(i)
 elif np.sum(strong)>8:doo.append(i)
 elif np.sum(light)>200:shade.append(i)
 elif np.sum(b<230)<6:blank.append(i)
 else:gray.append(i)
if __name__=='__main__':
 for name in ['header','inv','doo','shade','gray','blank']:
  a=globals()[name];print(name,len(a),int((N[np.array(a)-1]==312).sum()));
  if name in ['inv','gray','shade']:show(a,name,38,.76)
''');exec(open('classi.py').read())