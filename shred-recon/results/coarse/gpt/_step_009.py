import pickle
rs=pickle.load(open('rs','rb'));print([(i,rs[i]) for i in list(range(258,277))+list(range(347,363))]);print([(i,p,d,t) for i,(p,d,t) in enumerate(rs) if 290<max(d)<330 and i<275])