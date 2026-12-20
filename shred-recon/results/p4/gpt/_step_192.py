open('clean.py','w').write('''from common import *
imgs=np.load('inverted.npy');ind=np.load('index.npy');
def dilate(m,k=3):return cv2.dilate(m.astype(np.uint8),np.ones((k,k),np.uint8)).astype(bool)
def interp(a,back,fore):
 # recover colour on known paper and ink colour axis
 col=np.broadcast_to(np.asarray(fore,dtype='f'),a.shape)-back.astype('f');dif=a.astype('f')-back
 w=(dif*col).sum(2)/np.maximum(1,(col*col).sum(2));w=np.clip(w,0,1)
 # protect actual print edges, drop distant shadows
 w[~dilate(w>.46,5)]=0
 w[w<.046]=0;w[w>.956]=1
 return np.clip(back+col*w[:,:,None],0,255).round().astype('uint8')

def clean_letter(p):
 bg=np.full_like(p,[238,248,255]);
 for y in range(320,2001,88):bg[y:y+2,144:1585]=[232,214,201]
 bg[:,207:210]=[160,160,232]
 fg=np.full_like(p,[107,42,27]);fg[1850:1990,1330:1490]=[61,39,192]
 a=interp(p,bg,fg);return a

def clean_invoice(p):
 bg=np.full_like(p,255);blue=[121,78,31];bg[:273]=blue;bg[736:817,120:1609]=[245,238,232]
 for y in range(912,1393,96):bg[y:y+2,120:1609]=204
 bg[2048:2057,120:1609]=blue
 fg=np.zeros_like(p);fg[:273]=255;fg[320:490,:640]=blue;fg[320:640,800:1110]=85;fg[736:817]=blue;fg[1600:1740,:1344]=blue;fg[1600:1740,1344:]=[32,0,176];fg[1920:2030]=85;fg[2060:]=136
 a=interp(p,bg,fg);a[266:320]=bg[266:320];return a

def clean_doodle(p):
 palette=np.array([[255,255,255],[10,214,255],[3,183,255],[143,157,42],[255,134,58],[236,56,131],[34,34,34],[83,70,38],[7,86,251],[97,162,244],[70,57,230]])
 a=p.copy()
 # regions outside text have solid ink
 white=p.min(2);a[~dilate(white<145,5)]=255
 m=np.ones(white.shape,bool);m[974:1255,275:1480]=False;m[1978:2100,160:740]=False
 m&=white<255;v=a[m].astype('f');d=1e9;u=v.copy()
 for col in palette:
  delta=((v-col)**2).sum(1);z=delta<d;u[z]=col;d=np.minimum(d,delta)
 w=np.clip((90-np.sqrt(d))/45,0,1)[:,None];a[m]=np.round((1-w)*v+w*u).astype('uint8')
 for y1,y2,clr in [(970,1100,palette[-1]),(1100,1250,palette[3])]:
  b=a[y1:y2,295:1470];b[:]=interp(b,np.full_like(b,255),clr)
 # box has crisp lines
 # corner left x176..183, right x1545..1552, y944..951 and 1273..1280
 a[944:952,176:1553]=34;a[1273:1281,176:1553]=34
 a[944:1281,176:184]=34;a[944:1281,1545:1553]=34
 return a

def clean_photo(p):
 z=[0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,25,26,27,28,31,30,32,22,29,33,24,34,35,36,23,37,38,39]
 p=p.copy();p[1920:,224:1504]=np.hstack([p[1920:,224+32*i:256+32*i] for i in z]);a=np.full_like(p,255);a[96:1928,253:1474]=p[96:1928,253:1474]
 b=p[1930:2070,115:1000];a[1930:2070,115:1000]=interp(b,np.full_like(b,255),[35,35,35]);return a

def clean():
 for j,fn in enumerate([clean_photo,clean_letter,clean_invoice,clean_doodle]):
  a=fn(imgs[j]);cv2.imwrite(f'clean{j+1}.png',a);d=np.max(np.abs(imgs[j].astype('i')-a),axis=2);print(j,d.mean(),(d>50).sum(),(d>140).sum());
  z1=cv2.dilate(d.astype('uint8'),np.ones((5,5),np.uint8));cv2.imwrite(f'diff{j+1}.png',cv2.resize(z1,(540,698),interpolation=cv2.INTER_AREA))
if __name__=='__main__':clean()
''');exec(open('clean.py').read())