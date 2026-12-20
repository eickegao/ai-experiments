s=open('extract.py').read();print(s[-2200:]);s=s.split('out=[]')[0];s+= '''np.save('rr.npy',np.array([[x,y,w,h,t] for (x,y),(w,h),t in rects]))
''';exec(s.replace('][:30]','][:0]'))