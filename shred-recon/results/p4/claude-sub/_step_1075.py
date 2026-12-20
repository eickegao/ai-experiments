
s=open('final.py').read()
old=s[s.index("    res=pickle.load(open(letter_file,'rb'))"):s.index("    rows=pickle.load(open(photo_rows_file,'rb'))")]
new='''    red=pickle.load(open('letred.pkl','rb'))
    for r in range(1,7):
        ch,k=red[r]
        if k is None: k=2
        for idx,(i,o) in enumerate(ch):
            col=5+((idx-k+2)%44)
            put('L',r,col,i,o)
    _,gr=pickle.load(open('sig_greet.pkl','rb'))
    gr=gr[6:]+gr[:6]
    for k,(i,o) in enumerate(gr): put('L',0,9+k,i,o)
'''
s=s.replace(old,new)
open('final.py','w').write(s)
import final, pickle, json
grids,used=final.build()
final.render(grids)
print(len(used),{k:int((g[...,0]>=0).sum()) for k,g in grids.items()})
pickle.dump(grids,open('grids_final.pkl','wb'))
a=json.load(open('answers.json')); a['letter_recipient']='Clementine'; json.dump(a,open('answers.json','w'),indent=1)
