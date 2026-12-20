s=open('let.py').read().split('for j,l')[0]+'''ls[0]=[-301,383,1383,70,-218,418,-436,776,-808,936,1003,-1071,-1137,1241,1493]
for j in [2,4,5]:ls[j]=[i for i in ls[j] if abs(i) not in np.abs(ls[0])]
inks=[[i for i in l if np.min(get(i)[:,:,2])<145] for l in ls]
if __name__=='__main__':
 for j,l in enumerate(inks):
  print(j,len(l),l);show(l,'l'+str(j),22 if len(l)>17 else 17)
''';open('let.py','w').write(s);exec(s)