s=open('inv.py').read().split('if __name__')[0];open('inv2.py','w').write(s+'''for j,li in [(2,[-45,273,287,1103]),(3,[-307,106]),(4,[71,1470])]:
 for i in li:R[j].remove(i);U.append(abs(i))
if __name__=='__main__':
 for i in U:
  p=get(i);m=(p[:,:,1]<180).sum(1);I=np.where(m>0)[0];a=[(int(u.min()),int(u.max())) for u in np.split(I,np.where(np.diff(I)>5)[0]+1) if len(u)];print(i,p.min(),a,int((p[:,:,1]<180).sum()),int((p[:,:,1]<235).sum()))
''');exec(open('inv2.py').read())