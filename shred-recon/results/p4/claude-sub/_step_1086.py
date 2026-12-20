
import final, pickle, json, cv2, os
grids,used=final.build(photo_rows_file='photo_rows2.pkl')
final.render(grids)
pickle.dump(grids,open('grids_final.pkl','wb'))
print(len(used),{k:int((g[...,0]>=0).sum()) for k,g in grids.items()})
for k in range(1,5):
    im=cv2.imread(f'page{k}.png'); print(k,im.shape)
print(json.load(open('answers.json')))
