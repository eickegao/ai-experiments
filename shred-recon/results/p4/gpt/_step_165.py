from draft import *;import json;a=json.load(open('answers.json'));a.update(doodle_message='TREASURE IS UNDER THE THIRD OAK TREE',doodle_signed_by='Juno, age 7');json.dump(a,open('answers.json','w'),indent=2);print(a)
for i in [368,246,492,435,1505,453,1324,305,-1507,556,742,704]:
 p=get(i);print(i,edges([i])[:2],edges([i])[3][-6:],p.min(),np.sum(p<245,axis=(1,2)).max(),np.sum(p<245,axis=(0,2)).max())
print('orange',[(i,runs(get(i)[-1])) for i in [368,246,492,-305]])
print('line ends R4:');print([(i,get(i)[0].min()) for i in L[4]])