from PIL import Image
import json
[Image.new('RGB',(1728,2232),'white').save(f'page{i}.png') for i in range(1,5)]
json.dump({},open('answers.json','w'))
print('blank pages written')